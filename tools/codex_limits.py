"""Per-session Codex limits. Read only this child thread's incremental usage records."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

MODEL = 'gpt-6.3-astra'
LIMIT_EXIT = 125
ACCOUNTING_EXIT = 126


def price_units(usage):
    """Tenths of a microdollar, Standard 30-minute cache rates per request.
    https://developers.openai.com/api/docs/models/gpt-6.3-astra
    """
    n, cached, output = (usage[k] for k in ('input_tokens', 'cached_input_tokens', 'output_tokens'))
    write = usage.get('cache_write_input_tokens', 0)
    if any(type(x) is not int or x < 0 for x in (n, cached, output, write)) or cached + write > n:
        raise ValueError('invalid Codex usage')
    inp, hit, store, out = (160, 8, 200, 600) if n > 272000 else (80, 4, 100, 400)
    return (n - cached - write) * inp + cached * hit + write * store + output * out


class Meter:
    def __init__(self, out, turns, budget):
        self.out = Path(out)
        self.turns = turns
        self.budget = budget
        self.thread = self.rollout = None
        self.offsets = {}
        self.seen = set()
        self.units = 0
        self.pending = time.monotonic()
        self.calls_without_progress = 0
        self.total = 0
        self.completed = None

    def records(self, path):
        with path.open('rb') as f:
            f.seek(self.offsets.get(path, 0))
            while True:
                line = f.readline()
                if not line.endswith(b'\n'):
                    return
                self.offsets[path] = f.tell()
                if line.startswith(b'{'):
                    yield json.loads(line)

    @property
    def cost(self):
        return self.units / 10_000_000

    def sample(self, final=False):
        now = time.monotonic()
        for event in self.records(self.out):
            kind = event.get('type')
            if kind == 'thread.started':
                self.thread = event['thread_id']
                if not re.fullmatch('[a-f0-9-]{36}', self.thread):
                    raise ValueError('invalid thread ID')
            elif kind == 'item.started' and event['item']['type'] == 'tool_call':
                # The CLI can announce a call after its usage was already read.
                # Allow that skew, but catch a frozen rollout if calls keep coming.
                self.calls_without_progress += 1
                if self.calls_without_progress > 1 and self.pending is None:
                    self.pending = now
            elif kind == 'turn.completed':
                self.completed = event.get('usage')
        if self.thread and not self.rollout:
            sessions = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex') / 'sessions'
            self.rollout = next(sessions.glob(f'*/*/*/rollout-*-{self.thread}.jsonl'), None)
        if self.rollout:
            for event in self.records(self.rollout):
                # Model calls and their usage are ordered in the same file.
                # Nested CLI events (command_execution, file_change, etc.) are
                # tool work, possibly minutes after the model was charged.
                if event.get('type') == 'response_item':
                    item = event['payload']
                    if item.get('type') in ('custom_tool_call', 'function_call') and self.pending is None:
                        self.pending = now
                if event.get('type') != 'token_usage_record':
                    continue
                p = event['payload']
                if p['thread_id'] != self.thread or p['model'] != MODEL:
                    raise ValueError('unexpected Codex thread or unpriced model')
                response = p['response_id']
                if response in self.seen:
                    continue
                self.units += price_units(p['usage'])
                self.total += p['usage']['input_tokens'] + p['usage']['output_tokens']
                reported = p.get('thread_token_usage', {}).get('total_tokens', self.total)
                if reported > self.total:
                    raise ValueError('missing response usage records')
                self.seen.add(response)
                self.pending = None
                self.calls_without_progress = 0
        if self.cost >= self.budget:
            return 'USD limit'
        if len(self.seen) >= self.turns:
            return 'turn limit'
        if final and not self.seen:
            return 'no response usage'
        if final and self.pending is not None:
            return 'incomplete response usage'
        if final and self.completed and self.total < self.completed['input_tokens'] + self.completed['output_tokens']:
            return 'incomplete response usage'
        if self.pending is not None and now - self.pending > (30 if self.seen else 120):
            return 'missing live usage'


def supervise(proc, prompt, out, turns, budget, role, log, progress=None):
    """Bound one exec process. Never accept a partial result as a verifier verdict.
    PROGRESS(responses, usd) gets each live sample."""
    meter = Meter(out, turns, budget)
    reason = None
    try:
        while True:
            try:
                proc.communicate(prompt, timeout=0.25)
            except subprocess.TimeoutExpired:
                prompt = None
            final = proc.poll() is not None
            reason = meter.sample(final)
            if progress:
                progress(len(meter.seen), meter.cost)
            if reason or final:
                break
    except Exception as exc:
        reason = f'accounting error ({type(exc).__name__}: {exc})'
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    status = 'STOP ' + reason if reason else 'usage'
    log(f'Codex {role} {status}: {len(meter.seen)}/{turns} responses, '
        f'~${meter.cost:.6f}/${budget:g} Standard list price ({out})')
    with open(out, 'a', encoding='utf-8') as stream:
        print(json.dumps(dict(type='dsport.usage', responses=len(meter.seen),
                              standard_usd=meter.cost, stop=reason)), file=stream)
    if reason in ('USD limit', 'turn limit'):
        return LIMIT_EXIT
    return ACCOUNTING_EXIT if reason else proc.returncode


def selftest():
    """Simulate incremental CLI writes. No login, network or real worker."""
    from tempfile import TemporaryDirectory
    from unittest.mock import patch

    usage = dict(input_tokens=15578, cached_input_tokens=9728, output_tokens=65, reasoning_output_tokens=20)
    assert price_units(usage) == 532912
    assert price_units(dict(usage, input_tokens=272000, cached_input_tokens=0)) == 272000 * 80 + 65 * 400
    assert price_units(dict(usage, input_tokens=272001, cached_input_tokens=0)) == 272001 * 160 + 65 * 600
    with TemporaryDirectory() as tmp, patch.dict(os.environ, CODEX_HOME=tmp):
        folder = Path(tmp) / 'sessions/2026/12/16'
        folder.mkdir(parents=True)
        thread = '00000000-0000-0000-0000-000000000001'
        rollout = folder / f'rollout-test-{thread}.jsonl'
        out = Path(tmp) / 'events.jsonl'
        start = json.dumps(dict(type='thread.started', thread_id=thread))
        payload = dict(thread_id=thread, model=MODEL, response_id='one', usage=usage)
        record = json.dumps(dict(type='token_usage_record', payload=payload)) + '\n'
        rollout.write_text(record + record + record[:10], encoding='utf-8')
        out.write_text(start + '\n', encoding='utf-8')
        meter = Meter(out, 2, 10)
        assert meter.sample() is None and len(meter.seen) == 1
        with rollout.open('a', encoding='utf-8') as f:
            f.write(record.replace('"one"', '"two"')[10:])
        assert meter.sample() == 'turn limit' and len(meter.seen) == 2
        # w1-20261216-220314: a single model call edited a file, then ran
        # the harness. A late command start used to restart the 30s timer.
        with patch.object(time, 'monotonic', return_value=0) as clock:
            rollout.write_text(record, encoding='utf-8')
            meter = Meter(out, 220, 10)
            assert meter.sample() is None
            def emit(path, event):
                with path.open('a', encoding='utf-8') as stream:
                    print(json.dumps(event), file=stream)

            call = dict(type='response_item', payload=dict(type='custom_tool_call'))
            emit(rollout, call)
            emit(rollout, json.loads(record.replace('"one"', '"two"')))
            assert meter.sample() is None
            for kind in ('tool_call', 'file_change', 'command_execution', 'mcp_tool_call'):
                emit(out, dict(type='item.started', item=dict(type=kind)))
                assert meter.sample() is None
                clock.return_value += 3600
                assert meter.sample() is None
            assert len(meter.seen) == 2 and meter.units == 2 * price_units(usage)
            # A new model request with no corresponding usage still times out.
            emit(rollout, call)
            assert meter.sample() is None
            clock.return_value += 31
            assert meter.sample() == 'missing live usage'
            assert meter.sample(final=True) == 'incomplete response usage'
            emit(rollout, json.loads(record.replace('"one"', '"three"')))
            assert meter.sample() is None
            for _ in range(2):
                emit(out, dict(type='item.started', item=dict(type='tool_call')))
            assert meter.sample() is None
            clock.return_value += 31
            assert meter.sample() == 'missing live usage'
        out.write_text(start + '\n', encoding='utf-8')
        for role in ('worker', 'verifier'):
            for turns, budget, expected in ((1, 10, 'turn limit'), (220, .05, 'USD limit'),
                                            (220, 10, 'usage'), (220, 10, 'no response usage')):
                rollout.write_text('' if expected == 'no response usage' else record, encoding='utf-8')
                delay = 5 if expected.endswith('limit') else 0
                command = [sys.executable, '-c', 'import sys,time; sys.stdin.read(); '
                           'print(sys.argv[1],flush=True); time.sleep(float(sys.argv[2]))', start, str(delay)]
                messages = []
                with out.open('w', encoding='utf-8') as stream:
                    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=stream, text=True)
                    rc = supervise(proc, 'test', out, turns, budget, role, messages.append)
                assert proc.poll() is not None and expected in messages[0], messages
                expected_rc = {'usage': 0, 'no response usage': ACCOUNTING_EXIT}.get(expected, LIMIT_EXIT)
                assert rc == expected_rc, messages
