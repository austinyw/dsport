"""What each task has cost its unattended sessions, worker and verifier, over every resume (workers.py).

The ledger is work/worker-logs/task-spend.jsonl, append only. A session writes one line before it is launched
(log, slug, role, its dollar cap) and one when it ends (log, slug, dollars). A session whose second line is
missing, because the supervisor was killed, is priced from its log when the ledger is next read, so a restart
forgets nothing. A task's total counts the sessions since its claim began: resumes keep the claim, so they add
up; a task that was finished or dropped and is claimed again starts at zero.
Dollars are list prices: the session's own figure, or worker_status.read_log's estimate for a killed one, or
the session's whole cap when it did work that cannot be priced. Gemini verifiers report no price and are not counted.
"""
import json
import math
import os
import re
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worker_status  # noqa: E402

NAME = 'task-spend.jsonl'
MIN_SESSION = 1.0           # do not start a session with less than this left: a verifier run costs 0.5-0.9
_lock = threading.Lock()


def _append(folder, **line):
    with _lock, open(os.path.join(folder, NAME), 'a', encoding='utf-8') as f:
        f.write(json.dumps(line) + '\n')


def sessions(folder):
    """{log name: the merged start and end lines of that session}."""
    out = {}
    try:
        with open(os.path.join(folder, NAME), encoding='utf-8') as f:
            for line in f:
                try:
                    e = json.loads(line)
                    out.setdefault(e['log'], {}).update(e)
                except (ValueError, KeyError, TypeError):      # a line cut off by a kill
                    continue
    except FileNotFoundError:
        pass
    return out


def price(path, cap):
    """(dollars, slug) of the session that wrote the log PATH: the slug is the one its session.py start printed."""
    s = worker_status.read_log(path)
    usd, worked, unmetered = s['cost'], False, False
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                kind = e.get('type') if isinstance(e, dict) else None
                if kind in ('assistant', 'turn.started', 'item.started', 'item.completed'):
                    worked = True
                elif kind == 'dsport.usage':        # any other stop means usage records were missing
                    unmetered = e.get('stop') not in (None, 'USD limit', 'turn limit')
    except OSError:
        pass
    if unmetered:
        usd = max(usd or 0.0, cap)
    elif usd is None:
        usd = cap if worked else 0.0
    return usd, s.get('slug')


def begin(folder, log, slug, role, cap):
    _append(folder, log=os.path.basename(log), slug=slug, role=role, cap=cap, start=time.time())


def settle(folder, log, slug, cap, no_task=False):
    """Book the ended session LOG: on the task it claimed, else on SLUG (the one it was launched for), else, with
    NO_TASK, on none. Return (slug, dollars)."""
    usd, claimed = price(log, cap)
    slug = claimed or (None if no_task else slug)
    _append(folder, log=os.path.basename(log), slug=slug, usd=round(usd, 6), end=time.time())
    return slug, usd


def spent(folder, slug, since):
    """Dollars of SLUG's sessions that ended after SINCE (its claim's start) or never recorded an end."""
    total = 0.0
    for name, s in sessions(folder).items():
        if 'end' in s:
            if s.get('slug') == slug and s['end'] >= since:
                total += s['usd']
            continue
        path = os.path.join(folder, name)
        usd, claimed = price(path, s.get('cap') or 0.0)
        # the claim is made after the session starts: date an unfinished session by its log's last write
        at = os.path.getmtime(path) if os.path.exists(path) else s.get('start', 0)
        if (claimed or s.get('slug')) == slug and at >= since:
            total += usd
    return total


def task_cap(text, default):
    """The task file's own `budget_usd: N` (the user's answer to a spent budget), else DEFAULT."""
    front = re.match(r'---\r?\n(.*?)\r?\n---', text or '', re.S)
    m = re.search(r'(?m)^budget_usd:[ \t]*["\']?([\d.]+)["\']?[ \t]*(?:#.*)?\r?$', front.group(1)) if front else None
    try:
        return float(m.group(1)) if m else default
    except ValueError:
        return default


def allowance(session, cap, used):
    """Dollars the next session may spend: SESSION, or what the task has left; None when that is too little."""
    left = math.floor((cap - used) * 100 + 1e-6) / 100
    return None if left < min(MIN_SESSION, session) else min(session, left)


def selftest():
    import tempfile
    assert allowance(10, 30, 0) == 10 and allowance(10, 30, 23.456) == 6.54 and allowance(10, 30, 29.01) is None
    assert allowance(10, 30, 29) == 1 and allowance(.5, 1.5, 1) == .5 and allowance(10, 30, 31) is None
    assert task_cap('---\nbudget_usd: 45\n---\n', 30) == 45 and task_cap('---\r\nbudget_usd: 4.5\r\n---\r\n', 30) == 4.5
    assert task_cap('---\na: b\n---\nbudget_usd: 45\n', 30) == 30 and task_cap('', 30) == 30
    model = next(iter(worker_status.PRICES))

    def turn(mid, n):               # n million cache-read tokens
        return dict(type='assistant', message=dict(id=mid, model=model, content=[],
                                                   usage=dict(cache_read_input_tokens=n * 10**6)))
    rate = worker_status.PRICES[model][2]
    with tempfile.TemporaryDirectory() as tmp:
        def write(name, *events):
            path = os.path.join(tmp, name)
            with open(path, 'w', encoding='utf-8') as f:
                f.writelines(json.dumps(e) + '\n' for e in events)
            return path
        # worker, verifier, a resume: one total
        for name, role, usd in (('w1.jsonl', 'worker', 4.0), ('v1.jsonl', 'verifier', .75), ('w2.jsonl', 'worker', 2)):
            log = write(name, turn('m', 1), dict(type='result', total_cost_usd=usd))
            begin(tmp, log, 't', role, 10)
            assert settle(tmp, log, 't', 10) == ('t', usd)
        assert spent(tmp, 't', 0) == 6.75 and spent(tmp, 'other', 0) == 0
        assert spent(tmp, 't', time.time() + 60) == 0, 'sessions before the claim counted'
        # killed with its supervisor: no end line; priced from the log, also what came after its last result
        begin(tmp, write('k.jsonl', turn('a', 1), dict(type='result', total_cost_usd=1), turn('b', 5)), 't', 'worker', 10)
        assert abs(spent(tmp, 't', 0) - 7.75 - 5 * rate) < 1e-6, spent(tmp, 't', 0)
        begin(tmp, os.path.join(tmp, 'never-opened.jsonl'), 't', 'worker', 10)
        with open(os.path.join(tmp, NAME), 'a', encoding='utf-8') as f:
            f.write('{"log": "cut')
        assert abs(spent(tmp, 't', 0) - 7.75 - 5 * rate) < 1e-6, 'a session that never ran cost something'
        # Codex: metered, stopped for missing accounting (its cap), killed without a usage line (its cap)
        began = dict(type='turn.started')
        for stop, want in ((None, 2.5), ('USD limit', 2.5), ('missing live usage', 8)):
            log = write('c.jsonl', began, dict(type='dsport.usage', responses=3, standard_usd=2.5, stop=stop))
            assert price(log, 8)[0] == want, stop
        assert price(write('c.jsonl', began), 8)[0] == 8 and price(write('c.jsonl'), 8)[0] == 0
        # booked on the task the session really claimed; on none when it claimed nothing
        start = dict(type='assistant', message=dict(id='s', model=model, usage={}, content=[dict(
            type='tool_use', id='u', name='Bash', input=dict(command='python tools/session.py start'))]))
        done = dict(type='user', message=dict(content=[dict(type='tool_result', tool_use_id='u',
                                                            content='CLAIMED real: title')]))
        log = write('r.jsonl', start, done, dict(type='result', total_cost_usd=3))
        assert settle(tmp, log, 'expected', 10) == ('real', 3)
        log = write('n.jsonl', dict(type='result', total_cost_usd=.1))
        assert settle(tmp, log, 'expected', 10, no_task=True) == (None, .1)
    print('task_spend.py selftest: ok')


if __name__ == '__main__':
    selftest()
