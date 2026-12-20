r"""What every unattended worker is doing now: task, phase, wait reason, usage, builds and tests.

  .venv/Scripts/python.exe tools/worker_status.py              one snapshot
  .venv/Scripts/python.exe tools/worker_status.py --watch [S]  redraw every S seconds (default 10) until Ctrl+C
  .venv/Scripts/python.exe tools/worker_status.py --json       the same data for a script
  .venv/Scripts/python.exe tools/worker_status.py --history [TASK]   when each phase began, from the last supervisor
                                                               (with TASK: from every supervisor that ran it)
  .venv/Scripts/python.exe tools/worker_status.py --selftest

Read-only; works from any checkout. Sources:
- work/worker-logs/status-<pid>.json, written by each running workers.py (Board below): the phase and wait reason
  only the supervisor knows (idle, backoff, 5-hour limit, launch lock, verifying, merging). It is rewritten every
  BEAT_S, so a file older than STALE_S belongs to a killed supervisor and is reported as such, not as live.
- work/worker-logs/phases-<start>-<pid>.log, the durable record behind it (Board.track): one JSON line per phase
  change and, while a worker is active, per HEARTBEAT_S. It is only appended to and stays after the supervisor
  ends; without a final `stop` line the supervisor was killed. `progress_at` moves only on meaningful progress
  (read_log), `activity_at` on any output of the session, `at` on every line: a worker that is alive but stuck
  has a fresh `at` and an old `progress_at`.
- the session's stream-json log: the claimed task, the open command, turns and tokens.
- the process table: builds and test runs under the session's own process; work/build-pool.log: build slot waits.
- the worktree's build/: the last build's stamp and the gate receipts.

Claude reports a session's cost only in its `result` events. Until one comes the cost is an estimate from token
counts and PRICES, shown as `~$`; a model without a price there shows its tokens only.
"""
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

LOGS = os.path.join(paths.MAIN, 'work', 'worker-logs')
POOL_LOG = os.path.join(paths.MAIN, 'work', 'build-pool.log')
BEAT_S, STALE_S = 5, 30
SAMPLE_S, HEARTBEAT_S = 15, 60  # how often a session's log is read for progress, and an active worker recorded
QUIET = ('idle', 'waiting', 'backing off', 'stopped')   # phases without a heartbeat: nothing runs
DEAD_SHOWN_S = 24 * 3600        # a killed supervisor's leftover file is mentioned this long
# USD per million tokens: input, output, cache read, 1-hour cache write. Matches total_cost_usd of 149 finished
# worker sessions (2026-12-17); only used while a session has not reported its own cost.
PRICES = {'claude-opus-5-5': (4, 20, 0.2, 8)}
JOB = re.compile(r'\b(harness|build_game|build_ds2|gemrb_build)\.py\b|\bsession\.py["\']?\s+(gate)\b', re.I)

# a shell command that runs one of these tools, not one that reads or quotes it: python or a $variable comes first
RUN = r'(?:python(?:\.exe)?["\']?|\$\w+)\s+["\']?[^\s"\']*'


class Board:
    """The supervisor's side. Each worker thread describes itself with set(); threads that never called
    start_worker (selftests) are ignored. beat() writes the file; a failed write is repeated by the next one."""

    def __init__(self):
        self.lock, self.tls, self.path = threading.Lock(), threading.local(), None
        self.data = {'workers': {}}
        self.sizes, self.beats = {}, {}         # track's: log sizes seen, and when each worker was last recorded

    def open(self, folder, **info):
        self.path = os.path.join(folder, f'status-{os.getpid()}.json')
        history = os.path.join(folder, f'phases-{time.strftime("%Y%m%d-%H%M%S")}-{os.getpid()}.log')
        self.data.update(info, pid=os.getpid(), started=time.time(), history=history)
        with self.lock:
            self.record('start', **info)

    def start_worker(self, wid):
        self.tls.wid = str(wid)

    def set(self, phase, reason='', **more):
        """Replace this worker's entry: PHASE, why it waits, and any of until (epoch), slug, log, pid."""
        wid = getattr(self.tls, 'wid', None)
        if wid is None:
            return
        now = time.time()
        with self.lock:
            # a step of the supervisor is progress; from here on the session's own log moves it (track)
            w = self.data['workers'][wid] = dict(more, phase=phase, reason=reason, since=now, doing=phase,
                                                 doing_since=now, progress_at=now, progress=phase, activity_at=now)
            self.record('phase', wid, w, now)
        self.beat()

    def record(self, event, wid=None, w=None, now=None, **more):
        """Append one line to the phase history (self.lock held). A failed write must never stop a worker."""
        if not self.path:
            return
        now = now or time.time()
        line = dict(at=now, time=time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(now)), event=event, **more)
        if w is not None:
            self.beats[wid] = now
            line.update(worker=int(wid), task=w.get('slug'), phase=w['doing'], reason=w['reason'],
                        since=w['doing_since'], progress_at=w['progress_at'], progress=w['progress'],
                        activity_at=w['activity_at'], turns=w.get('turns'), log=w.get('log'))
        try:
            with open(self.data['history'], 'a', encoding='utf-8') as f:
                f.write(json.dumps(line) + '\n')
                f.flush()
                os.fsync(f.fileno())
        except OSError:
            pass

    def track(self, now=None):
        """Read the sessions' logs: move each worker's progress, record its new phase or its heartbeat."""
        now = now or time.time()
        with self.lock:
            workers = dict(self.data['workers'])
        for wid, w in workers.items():
            log = None
            try:
                if w['phase'] in ('working', 'verifying') and w.get('log'):
                    size = os.path.getsize(w['log'])
                    if self.sizes.get(wid) != (w['log'], size):
                        log = read_log(w['log'])
                        doing, _ = phase_of(w, log, open_jobs(log))
                        self.sizes[wid] = (w['log'], size)
            except Exception:           # an unknown event shape or a missing log: the heartbeat still counts
                log = None
            with self.lock:
                if self.data['workers'].get(wid) is not w:      # set() replaced it meanwhile
                    continue
                event = 'beat'
                if log:
                    w.update(activity_at=now, turns=log['turns'], slug=w.get('slug') or log['slug'])
                    if log['progress_n'] != w.get('progress_n', 0):
                        w.update(progress_n=log['progress_n'], progress=log['progress'],
                                 progress_at=log['progress_at'] or now)     # Codex events carry no time
                    if doing != w['doing']:
                        w.update(doing=doing, doing_since=now)
                        event = 'phase'
                if event == 'phase' or (w['phase'] not in QUIET and now - self.beats.get(wid, 0) >= HEARTBEAT_S):
                    self.record(event, wid, w, now)

    def update(self, **more):
        """Add to this worker's entry, written with the next beat."""
        wid = getattr(self.tls, 'wid', None)
        if wid is not None:
            with self.lock:
                self.data['workers'].setdefault(wid, {}).update(more)

    def beat(self):
        if not self.path:
            return
        with self.lock:
            try:
                with open(self.path + '.tmp', 'w', encoding='utf-8') as f:
                    json.dump(self.data, f)
                os.replace(self.path + '.tmp', self.path)
            except OSError:             # a reader has it open: status must never stop a worker
                pass

    def close(self):
        with self.lock:
            self.record('stop')
            path, self.path = self.path, None
        if path:
            try:
                os.remove(path)
            except OSError:
                pass


def epoch(stamp):
    try:
        return datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp()
    except (AttributeError, ValueError):
        return None


def when(event):
    """The time of a stream-json event: messages carry `timestamp`, the others `written_at`."""
    return epoch(event.get('written_at') or event.get('timestamp'))


def text_of(content):
    if isinstance(content, str):
        return content
    return '\n'.join(c.get('text') or '' for c in content or [] if isinstance(c, dict))


def read_log(path):
    """What a session's stream-json log says so far: slug, turns, cost (exact or estimated), tokens, open commands,
    whether it edited anything, its last tool and the last `N/N passed` line a command printed.

    progress_n, progress_at, progress: how many steps of meaningful progress, the last one's time and what it was. A
    step is a finished tool call with something new in it: not thinking, text or a call still running, not a call
    repeated with the same result (polling), not a failed call unless it is a build or test run (its failure is
    news). A background job counts again when it ends."""
    s = dict(slug=None, turns=0, cost=None, estimated=False, tokens=0, open=[], edited=False, last='', tests='',
             ended=False, progress_n=0, progress_at=None, progress='')
    tools, tasks, usage, models = {}, {}, {}, {}
    chars, thinking, spent, settled = {}, 0, 0.0, set()
    results = set()

    def step(e, t, failed=False, result=None):
        if failed and not job_kind(t['cmd']):
            return
        if result is not None:
            key = hash((t['name'], t.get('key') or t['cmd'], result))
            if key in results:
                return
            results.add(key)
        s['progress_n'] += 1
        s['progress_at'] = when(e)
        s['progress'] = f'{t["name"]}: {" ".join((t["what"] or t["cmd"]).split())[:100]}'.rstrip(': ')

    def output(cmd, text):
        if re.search(RUN + r'session\.py["\']?\s+start\b', cmd):
            for m in re.finditer(r'^(?:CLAIMED|RESUME) ([\w-]+)', text, re.M):
                s['slug'] = m.group(1)
        if re.search(RUN + r'(?:harness\.py|session\.py["\']?\s+gate)\b', cmd):
            for m in re.finditer(r'^\d+/\d+ passed\b[^\r\n]{0,60}', text, re.M):
                s['tests'] = m.group(0)

    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            lines = f.readlines()
    except OSError:
        return s
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:              # a crash message, or the line being written now
            continue
        if not isinstance(e, dict):
            continue
        kind, sub = e.get('type'), e.get('subtype')
        if kind == 'assistant':
            s['ended'] = False
            msg = e.get('message') or {}
            mid = msg.get('id')
            usage[mid], models[mid] = msg.get('usage') or {}, msg.get('model')
            for c in msg.get('content') or []:
                if c.get('type') == 'tool_use':
                    inp = c.get('input') or {}
                    cmd = str(inp.get('command') or inp.get('file_path') or inp.get('path') or '')
                    tools[c['id']] = dict(name=c.get('name') or '?', cmd=cmd, what=inp.get('description') or '',
                                          since=when(e), key=json.dumps(inp, sort_keys=True))
                    s['last'] = c.get('name') or '?'
                    s['edited'] |= s['last'] in ('Edit', 'Write', 'NotebookEdit')
                    chars[mid] = chars.get(mid, 0) + len(json.dumps(inp))
                else:
                    chars[mid] = chars.get(mid, 0) + len(c.get('text') or '')
        elif kind == 'user':
            for c in (e.get('message') or {}).get('content') or []:
                if isinstance(c, dict) and c.get('type') == 'tool_result':
                    t = tools.get(c.get('tool_use_id'))
                    if t:
                        t['done'] = True
                        output(t['cmd'], text_of(c.get('content')))
                        step(e, t, c.get('is_error'), text_of(c.get('content')))
        elif kind == 'system' and sub == 'task_started':
            t = tools.get(e.get('tool_use_id')) or {}
            tasks[e.get('task_id')] = dict(name=t.get('name', 'task'), cmd=t.get('cmd', ''),
                                           what=e.get('description') or '', since=when(e),
                                           tool=e.get('tool_use_id'))
        elif kind == 'system' and sub in ('task_notification', 'task_updated'):
            if sub == 'task_notification' or (e.get('patch') or {}).get('status') in ('completed', 'failed', 'killed'):
                t = tasks.pop(e.get('task_id'), None)
                if t and (tools.get(t['tool']) or {}).get('done'):      # a foreground call counts by its result
                    status = e.get('status') or (e.get('patch') or {}).get('status')
                    step(e, t, status != 'completed')
        elif kind == 'system' and sub == 'thinking_tokens':
            thinking += e.get('estimated_tokens_delta') or 0
        elif kind == 'result':
            s['ended'] = True
            if isinstance(e.get('total_cost_usd'), (int, float)):
                spent, thinking = e['total_cost_usd'], 0
                settled = set(usage)
        # Codex
        elif kind in ('item.started', 'item.completed') and (e.get('item') or {}).get('type') == 'command_execution':
            item = e['item']
            cmd = item.get('command') or ''
            tools[item.get('id')] = dict(name='shell', cmd=cmd, what='', since=None, done=kind == 'item.completed')
            s['last'] = 'shell'
            if kind == 'item.completed':
                output(cmd, item.get('aggregated_output') or '')
                step(e, tools[item.get('id')], item.get('exit_code'), item.get('aggregated_output') or '')
        elif kind in ('item.started', 'item.completed') and (e.get('item') or {}).get('type') == 'file_change':
            s['edited'], s['last'] = True, 'Edit'
            if kind == 'item.completed':
                step(e, dict(name='Edit', cmd='', what=''), e['item'].get('status') == 'failed')
        elif kind == 'dsport.usage':
            s['turns'], spent, s['ended'] = e.get('responses') or 0, e.get('standard_usd') or 0.0, True
    for mid, u in usage.items():
        s['tokens'] += sum(u.get(k) or 0 for k in ('input_tokens', 'cache_read_input_tokens',
                                                   'cache_creation_input_tokens', 'output_tokens'))
        if mid in settled:
            continue
        s['estimated'] = True
        price = PRICES.get(models[mid])
        if price is None or spent is None:
            spent = None
            continue
        # a streamed event carries the output count at its start: take the text's size when that is larger
        out = max(u.get('output_tokens') or 0, chars.get(mid, 0) / 3.5)
        spent += ((u.get('input_tokens') or 0) * price[0] + out * price[1]
                  + (u.get('cache_read_input_tokens') or 0) * price[2]
                  + (u.get('cache_creation_input_tokens') or 0) * price[3]) / 1e6
    if spent and s['estimated'] and thinking:
        last = PRICES.get(next(reversed(models.values())))
        spent += thinking * last[1] / 1e6 if last else 0
    s['turns'] = s['turns'] or len(usage)
    s['cost'] = spent if usage or spent else None
    in_tasks = {t['tool'] for t in tasks.values()}
    s['open'] = list(tasks.values()) + [t for i, t in tools.items() if not t.get('done') and i not in in_tasks]
    return s


def job_kind(cmd):
    """build, test or gate when the shell command CMD runs one of those tools, else ''."""
    m = re.search(RUN + r'(?:(harness)|build_game|build_ds2|gemrb_build|session(?=\.py["\']?\s+gate\b))\.py\b', cmd, re.I)
    if not m:
        return ''
    return 'test' if m.group(1) else 'gate' if 'session.py' in m.group(0).lower() else 'build'


def open_jobs(log):
    """The builds and test runs a session's LOG shows open, for phase_of where the process table is too slow."""
    return [dict(kind=k, wait='') for k in (job_kind(t['cmd']) for t in log['open']) if k]


def process_table():
    """{pid: dict(ppid, name, cmd, start)} of every process; {} where it cannot be read."""
    if os.name != 'nt':
        return {}
    script = ('[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process | ForEach-Object { '
              '[pscustomobject]@{p=$_.ProcessId;pp=$_.ParentProcessId;n=$_.Name;c=$_.CommandLine;'
              's=if($_.CreationDate){([DateTimeOffset]$_.CreationDate).ToUnixTimeSeconds()}else{0}} } '
              '| ConvertTo-Json -Compress')
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-Command', script], capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=60)
        return {p['p']: dict(ppid=p['pp'], name=(p['n'] or '').lower(), cmd=p['c'] or '', start=p['s'])
                for p in json.loads(r.stdout)}
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return {}


def descendants(root, table):
    """PIDs under ROOT. A child is never older than its parent: an older one only has a reused parent PID."""
    kids, todo = {}, [root]
    for pid, p in table.items():
        kids.setdefault(p['ppid'], []).append(pid)
    found = set()
    while todo:
        pid = todo.pop()
        for c in kids.get(pid, ()):
            if c not in found and c != root and table[c]['start'] >= table.get(pid, {}).get('start', 0):
                found.add(c)
                todo.append(c)
    return found


def jobs_of(root, table, pool):
    """The builds and test runs under process ROOT: kind, label, since and the build slot it waits for."""
    if not root:
        return []
    under = descendants(root, table)
    found = {}
    for pid in under:
        m = JOB.search(table[pid]['cmd']) if table[pid]['name'].startswith('python') else None
        if m:
            found[pid] = (m, table[pid]['cmd'][m.start():])
    # a venv's python.exe runs the real interpreter as a child with the same arguments: keep only that child
    twins = {table[pid]['ppid'] for pid, (_, cmd) in found.items() if found.get(table[pid]['ppid'], ('', None))[1] == cmd}
    jobs = []
    for pid in sorted(set(found) - twins, key=lambda p: table[p]['start']):
        p, (m, cmd) = table[pid], found[pid]
        kind = 'gate' if m.group(2) else 'test' if m.group(1).lower() == 'harness' else 'build'
        below = descendants(pid, table)
        waits = next((w for q in {pid} | below for w in [pool.get(q)] if w and w[0] == 'wait'), None)
        remote = next((w for q in {pid} | below for w in [pool.get(q)] if w and w[0] == 'remote-take'), None)
        label = re.sub(r'\S+[\\/]', '', ' '.join(cmd.replace('"', '').split()))[:80]
        jobs.append(dict(kind=kind, label=label + (f' (Stage A on {remote[2]})' if remote and len(remote) > 2 else ''),
                         since=p['start'], gemrb=sum(table[c]['name'] == 'gemrb.exe' for c in below),
                         wait=waits[1] if waits else ''))
    return jobs


def pool_state(path=None, tail=64 * 1024):
    """{pid: (its last event, pool name, slot)} from the end of the build pool's log."""
    out = {}
    try:
        with open(path or POOL_LOG, 'rb') as f:
            f.seek(max(0, os.path.getsize(path or POOL_LOG) - tail))
            for line in f.read().decode('utf-8', 'replace').splitlines():
                p = line.split('\t')
                if len(p) >= 4 and p[1].isdigit():
                    out[int(p[1])] = (p[3], p[2], p[4] if len(p) > 4 else '')
    except OSError:
        pass
    return out


def artifacts(wt):
    """(last builds, last gate receipts) of a worktree, as short texts."""
    builds, tests = [], []
    for game, stamp in (('DS1', 'BUILD_STAMP.json'), ('DS2', 'BUILD_STAMP-ds2.json')):
        try:
            at = os.path.getmtime(os.path.join(wt, 'build', stamp))
            builds.append(f'{game} built {clock(at)}')
        except OSError:
            pass
        try:
            with open(os.path.join(wt, 'build', f'receipt-{game.lower()}.json'), encoding='utf-8') as f:
                r = json.load(f)
            tests.append(f'{game} {r["scope"]} {r["summary"]} [{clock(time.mktime(time.strptime(r["at"], "%Y-%m-%d %H:%M:%S")))}]')
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return builds, tests


def clock(at):
    t = time.localtime(at)
    return time.strftime('%H:%M' if t[:3] == time.localtime()[:3] else '%Y-%m-%d %H:%M', t)


def span(seconds):
    m = max(0, int(seconds)) // 60
    return f'{m // 60} h {m % 60:02} min' if m >= 60 else f'{m} min' if m else f'{max(0, int(seconds))} s'


def phase_of(w, log, jobs):
    """(phase, wait reason) of a worker from its supervisor entry W, its session's LOG and its running JOBS."""
    phase, reason = w.get('phase') or '?', w.get('reason') or ''
    if phase not in ('working', 'verifying'):
        return phase, reason
    for j in jobs:
        if j['wait']:
            return 'building', f'waiting for a build slot ({j["wait"]})'
    if jobs:
        kinds = {j['kind'] for j in jobs}
        doing = 'gating' if 'gate' in kinds else 'testing' if 'test' in kinds else 'building'
    else:
        cmds = ' '.join(t['cmd'] for t in log['open'])
        if phase == 'working' and not (w.get('slug') or log['slug']):     # the supervisor claims before the session
            doing = 'claiming'
        elif re.search(RUN + r'session\.py["\']?\s+(finish|park)\b', cmds):
            doing = 'finishing'
        else:
            doing = 'editing' if log['edited'] else 'reading'
    if phase == 'verifying':
        doing = 'verifying' + (f' ({doing})' if jobs else '')
    if log['open']:
        t = log['open'][-1]
        what = ' '.join((t['what'] or t['cmd'] or t['name']).split())[:70]
        reason = f'on {t["name"]}: {what}' + (f' ({span(time.time() - t["since"])})' if t['since'] else '')
    else:
        reason = 'session ended, supervisor closing it' if log['ended'] else 'on the model'
    return doing, reason


def collect(folder=None, table=None, pool=None, now=None):
    """(supervisors, dead): every live supervisor with its described workers; dead lists leftover status files."""
    now, live, dead = now or time.time(), [], []
    for path in sorted(glob.glob(os.path.join(folder or LOGS, 'status-*.json'))):
        try:
            age = now - os.path.getmtime(path)
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if age > STALE_S:
            if age < DEAD_SHOWN_S:
                dead.append(dict(pid=d.get('pid'), last_seen=now - age, file=path, workers=d.get('workers') or {}))
        else:
            live.append(d)
    if live and table is None:
        table = process_table()
    pool = pool_state() if pool is None else pool
    claims = {}
    try:
        with open(os.path.join(paths.MAIN, '.git', 'dsport-claims.json'), encoding='utf-8') as f:
            claims = json.load(f)
    except (OSError, ValueError):
        pass
    for d in live:
        rows = []
        for wid, w in sorted(d.get('workers', {}).items(), key=lambda kv: int(kv[0])):
            log = read_log(w['log'] if w.get('log') else '')
            jobs = jobs_of(w.get('pid'), table or {}, pool)
            phase, reason = phase_of(w, log, jobs)
            slug = w.get('slug') or log['slug']
            wt = (claims.get(slug) or {}).get('worktree')
            builds, tests = artifacts(paths.local_path(wt)) if wt else ([], [])
            turns, cost, est = log['turns'], log['cost'], log['estimated']
            if 'responses' in w and not log['ended']:          # Codex: the supervisor meters it live
                turns, cost, est = w['responses'], w['usd'], False
            rows.append(dict(worker=int(wid), task=slug, phase=phase, wait=reason, since=w.get('since'),
                             until=w.get('until'), turns=turns, cost_usd=cost, cost_estimated=est,
                             tokens=log['tokens'], jobs=jobs, builds=builds, tests=tests,
                             last_test=log['tests'], log=w.get('log'), progress_at=w.get('progress_at'),
                             progress=w.get('progress'), activity_at=w.get('activity_at')))
        live[live.index(d)] = dict({k: v for k, v in d.items() if k != 'workers'}, workers=rows)
    return live, dead


def render(live, dead):
    out = []
    for d in live:
        out.append(f'{time.strftime("%H:%M:%S")} supervisor {d["pid"]}: {d.get("n", "?")} worker(s) on '
                   f'{d.get("engine", "?")}, verifier {d.get("verifier") or "off"}, up {span(time.time() - d["started"])}'
                   + (', STOP requested' if os.path.exists(os.path.join(paths.MAIN, 'work', 'workers.stop')) else ''))
        for r in d['workers']:
            out.append(f'w{r["worker"]}  {r["task"] or "-"}')
            wait = r['wait'] + (f' until {clock(r["until"])}' if r['until'] else '')
            out.append(f'    phase  {r["phase"]}, {span(time.time() - (r["since"] or time.time()))}')
            if wait:
                out.append(f'    wait   {wait}')
            if r['log'] and r['progress_at']:
                out.append(f'    progress {span(time.time() - r["progress_at"])} ago ({r["progress"]}), '
                           f'last output {span(time.time() - r["activity_at"])} ago')
            if r['log']:
                cost = '' if r['cost_usd'] is None else \
                    f', {"~" if r["cost_estimated"] else ""}${r["cost_usd"]:.2f} of ${d.get("budget", 0):g}'
                tok = f', {r["tokens"] / 1e6:.2f}M tokens' if r['tokens'] else ''
                out.append(f'    usage  {r["turns"]}/{d.get("max_turns", "?")} turns{cost}{tok}')
            now = {k: [f'{j["label"]} ({span(time.time() - j["since"])}'
                       + (f', {j["gemrb"]} GemRB' if j['gemrb'] else '') + ')'
                       for j in r['jobs'] if (j['kind'] == 'build') == (k == 'build')] for k in ('build', 'test')}
            builds = ['running ' + x for x in now['build']] + r['builds']
            tests = ['running ' + x for x in now['test']] + r['tests']
            if r['last_test']:
                tests.append(f'last printed: {r["last_test"]}')
            if r['task']:
                out.append('    build  ' + ('; '.join(builds) or 'none'))
                out.append('    tests  ' + ('; '.join(tests) or 'none'))
    if not live:
        out.append('no running workers (a workers.py started before this command existed does not report here)')
    for d in dead:
        out.append(f'supervisor {d["pid"]} was killed: last seen {clock(d["last_seen"])} ({d["file"]})')
        for wid, w in sorted(d['workers'].items(), key=lambda kv: int(kv[0])):
            if w.get('log') and w.get('progress_at'):
                out.append(f'    w{wid} was {w["doing"]} on {w.get("slug") or "-"}, '
                           f'last progress {clock(w["progress_at"])} ({w["progress"]})')
    return '\n'.join(out)


def history(task=None, folder=None):
    """The phase changes of the newest supervisor, or of every supervisor that ran TASK, one line each. The last
    line of a worker is its latest heartbeat: that phase lasted at least until then."""
    files = sorted(glob.glob(os.path.join(folder or LOGS, 'phases-*.log')), key=os.path.basename)
    out = []
    for path in files if task else files[-1:]:
        beats = {}

        def show(r, word):
            if not task or r.get('task') == task:
                out.append(f'{r["time"]} w{r["worker"]} {r["task"] or "-"}: {word}{r["phase"]}'
                           f'{" " + r["reason"] if r["reason"] else ""}, {r["turns"] or 0} turns, last progress '
                           f'{clock(r["progress_at"])} ({r["progress"]})')
        with open(path, encoding='utf-8') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:          # cut off when the machine went down
                    continue
                if r['event'] == 'beat':
                    beats[r['worker']] = r
                elif r['event'] == 'phase':
                    beats.pop(r['worker'], None)
                    show(r, '')
                elif not task:
                    out.append(f'{r["time"]} supervisor {r["event"]}')
        for r in beats.values():
            show(r, 'still ')
    return '\n'.join(out) or 'no phase history' + (f' for {task}' if task else '')


def selftest():
    import tempfile
    now = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        def write(name, events):
            path = os.path.join(tmp, name)
            with open(path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(json.dumps(e) for e in events) + '\n{"type": "assis')      # a half-written line
            return path

        def use(i, mid, name, **inp):
            return dict(type='assistant', message=dict(id=mid, model='claude-opus-5-5', usage=dict(
                input_tokens=1000, output_tokens=1, cache_read_input_tokens=100000, cache_creation_input_tokens=1000),
                content=[dict(type='tool_use', id=i, name=name, input=inp)]))

        def done(i, text):
            return dict(type='user', message=dict(content=[dict(type='tool_result', tool_use_id=i, content=text)]))
        first = [use('t1', 'm1', 'PowerShell', command='python tools/session.py start'),
                 done('t1', 'CLAIMED my-task: x\nWORKTREE y'),
                 use('t2', 'm2', 'Bash', command='cat notes'), done('t2', 'CLAIMED other-task: quoted\n3/4 passed'),
                 use('t2b', 'm2', 'Grep', command='rg -e "session.py start" tools/harness.py'),
                 done('t2b', 'CLAIMED quoted: x\n5/6 passed in 1s')]
        log = read_log(write('a.jsonl', first))
        assert (log['slug'], log['turns'], log['open'], log['tests']) == ('my-task', 2, [], ''), log
        # two messages at 4 + 20 (100k cache reads at 0.2) + 8 per mille = 0.032 each, plus a little output
        assert log['estimated'] and 0.064 < log['cost'] < 0.066, log
        assert phase_of(dict(phase='working'), log, []) == ('reading', 'on the model')
        # the supervisor claims now: a session log without a CLAIMED line reads or edits its entry's task
        unclaimed = read_log(write('n.jsonl', first[2:]))
        assert not unclaimed['slug'], unclaimed
        assert phase_of(dict(phase='working', slug='my-task'), unclaimed, []) == ('reading', 'on the model')
        assert phase_of(dict(phase='working'), unclaimed, [])[0] == 'claiming'
        # a result's cost is exact; a background task stays open until its notification
        bg = first + [dict(type='result', total_cost_usd=0.5), use('t3', 'm3', 'Edit', file_path='f'), done('t3', 'ok'),
                      use('t4', 'm4', 'Bash', command='python tools/harness.py --all', description='Run the suite'),
                      dict(type='system', subtype='task_started', task_id='b', tool_use_id='t4',
                           description='Run the suite'), done('t4', 'running in background')]
        log = read_log(write('b.jsonl', bg))
        assert log['estimated'] and 0.56 < log['cost'] < 0.57 and len(log['open']) == 1, log
        assert phase_of(dict(phase='working'), log, []) == ('editing', 'on Bash: Run the suite')
        assert phase_of(dict(phase='idle', reason='no free task'), log, []) == ('idle', 'no free task')
        ended = bg + [dict(type='system', subtype='task_notification', task_id='b', status='completed'),
                      use('t5', 'm5', 'Bash', command='python tools/harness.py x'),
                      done('t5', '12/12 passed in 4s (-j4)'), dict(type='result', total_cost_usd=0.7)]
        log = read_log(write('c.jsonl', ended))
        assert (log['cost'], log['estimated'], log['open'], log['tests']) == (0.7, False, [], '12/12 passed in 4s (-j4)')
        # an unpriced model shows no cost
        other = use('t1', 'm1', 'Read', file_path='f')
        other['message']['model'] = 'x'
        assert read_log(write('d.jsonl', [other]))['cost'] is None
        # Codex
        log = read_log(write('e.jsonl', [
            dict(type='item.completed', item=dict(id='i1', type='command_execution', aggregated_output='RESUME cx (idle)',
                 command="pwsh -Command 'python tools/session.py start --agent codex'")),
            dict(type='item.started', item=dict(id='i2', type='command_execution', command='rg x'))]))
        assert log['slug'] == 'cx' and [t['cmd'] for t in log['open']] == ['rg x'], log
        # processes: the venv pair counts once, another session's build and a reused parent PID not at all
        cmd = r'"D:\v\python.exe" tools/build_game.py ab'

        def proc(pp, name, c='', start=10):
            return dict(ppid=pp, name=name, cmd=c, start=start)
        table = {1: proc(0, 'claude.exe', start=5), 2: proc(1, 'pwsh.exe', 'pwsh -c ' + cmd), 3: proc(2, 'python.exe', cmd),
                 4: proc(3, 'python.exe', cmd), 5: proc(0, 'python.exe', cmd), 6: proc(1, 'python.exe', cmd, 1),
                 7: proc(1, 'python.exe', 'python tools/harness.py --all'), 8: proc(7, 'gemrb.exe')}
        jobs = jobs_of(1, table, {4: ('wait', 'ds1 Stage A'), 5: ('wait', 'x')})
        assert [(j['kind'], j['label'], j['gemrb'], j['wait']) for j in jobs] == [
            ('build', 'build_game.py ab', 0, 'ds1 Stage A'), ('test', 'harness.py --all', 1, '')], jobs
        assert phase_of(dict(phase='working'), log, jobs)[1] == 'waiting for a build slot (ds1 Stage A)'
        assert phase_of(dict(phase='verifying'), log, jobs[1:])[0] == 'verifying (testing)'
        # the board: what a worker thread sets is what collect shows; a stale file is not a live supervisor
        board = Board()
        board.set('ignored')                                    # no start_worker: a selftest thread
        board.open(tmp, n=1, engine='opus', verifier='claude', max_turns=220, budget=10)
        board.start_worker(1)
        board.set('working', log=os.path.join(tmp, 'a.jsonl'), pid=1)
        live, dead = collect(tmp, table, {})
        row = live[0]['workers'][0]
        assert (row['task'], row['phase'], len(row['jobs']), dead) == ('my-task', 'testing', 2, []), live
        text = render(live, dead)
        assert 'w1  my-task' in text and '2/220 turns, ~$0.06 of $10' in text and 'running harness.py --all' in text, text
        board.set('idle', 'no free task', until=now + 60)
        assert 'idle, 0 s\n    wait   no free task until' in render(*collect(tmp, table, {}))
        os.utime(board.path, (now - 60, now - 60))
        live, dead = collect(tmp, table, {})
        assert not live and dead[0]['pid'] == os.getpid() and 'was killed' in render(live, dead)
        board.close()
        assert collect(tmp, table, {}) == ([], []) and 'no running workers' in render([], [])
    # progress: new results only, a failed build but no other failed call, a background job again at its end
    def at(e, sec):
        return dict(e, timestamp=f'2026-12-17T05:00:{sec:02}.000Z')

    def count(events):
        log = read_log(write('p.jsonl', events))
        return log['progress_n'], log['progress'], log['progress_at'] and log['progress_at'] % 60
    with tempfile.TemporaryDirectory() as tmp:
        poll = [use('a', 'm1', 'Bash', command='tail x'), at(done('a', 'same'), 1),
                use('b', 'm2', 'Bash', command='tail x'), at(done('b', 'same'), 2)]
        assert count(poll[:1]) == (0, '', None) and count(poll) == (1, 'Bash: tail x', 1), count(poll)
        bad = at(done('c', 'Exit code 1'), 3)
        bad['message']['content'][0]['is_error'] = True
        assert count(poll + [use('c', 'm3', 'Bash', command='ls nope'), bad])[0] == 1
        build = [use('c', 'm3', 'Bash', command='$VENV tools/build_game.py b'), bad]
        assert count(poll + build) == (2, 'Bash: $VENV tools/build_game.py b', 3)
        job = [use('d', 'm4', 'Bash', command='python tools/harness.py --all'),
               dict(type='system', subtype='task_started', task_id='j', tool_use_id='d', description='Suite')]
        end = dict(type='system', subtype='task_notification', task_id='j', status='completed',
                   written_at='2026-12-17T05:00:09.000Z')
        assert count(job + [end, at(done('d', 'ok'), 9)])[0] == 1       # foreground: the result alone
        assert count(job + [at(done('d', 'in background'), 4), end]) == (2, 'Bash: Suite', 9)
        for cmd, want in (('python tools/session.py gate x', 'gate'), ('python tools/session.py finish x', ''),
                          ('"D:/v/python.exe" tools/harness.py a', 'test'), ('rg x tools/harness.py', '')):
            assert job_kind(cmd) == want, cmd
        # track: an old progress time under a fresh heartbeat, the phase from the log, all of it on disk afterwards
        board = Board()
        board.open(tmp, n=1)
        board.start_worker(1)
        path = write('t.jsonl', first)
        board.set('working', log=path)
        t0 = time.time()
        board.track(t0 + 15)
        board.track(t0 + 30)                                            # nothing new, and no heartbeat due yet
        board.track(t0 + 80)
        write('t.jsonl', first + job)
        board.track(t0 + 95)
        os.remove(path)
        board.track(t0 + 160)                                           # an unreadable log does not stop the beat
        saved = board.data['history']
        board.set('idle', 'no free task')
        board.track(t0 + 900)                                           # idle: no heartbeat
        board.close()
        rows = [json.loads(x) for x in open(saved, encoding='utf-8')]
        assert [(r['event'], r.get('phase')) for r in rows] == [
            ('start', None), ('phase', 'working'), ('phase', 'reading'), ('beat', 'reading'), ('phase', 'testing'),
            ('beat', 'testing'), ('phase', 'idle'), ('stop', None)], rows
        assert rows[3]['task'] == 'my-task' and rows[3]['progress_at'] == rows[2]['progress_at'] == t0 + 15, rows[3]
        assert rows[3]['activity_at'] == t0 + 15 and rows[5]['since'] == rows[5]['activity_at'] == t0 + 95, rows[5]
        assert 'my-task: testing' in history('my-task', tmp) and 'still testing' not in history('my-task', tmp)
        assert history('other', tmp) == 'no phase history for other' and 'supervisor stop' in history(None, tmp)
    print('worker_status.py selftest: ok')


def limits():
    """The shared limits in use now (tools/resources.py), as a last block of the status."""
    import resources, buildslots
    remote = [f'remote slots {name} ({tier}): {held}/{lanes} held' + (f', DOWN: {down}' if down else '')
              for name, tier, held, lanes, down in buildslots.remote_state()]
    return '\nshared limits\n' + '\n'.join('    ' + x for x in resources.usage() + remote)


def main(args):
    if args == ['--selftest']:
        return selftest()
    if args == ['--json']:
        live, dead = collect()
        return print(json.dumps(dict(supervisors=live, dead=dead), indent=1))
    if args[:1] == ['--history'] and len(args) <= 2:
        return print(history(*args[1:]))
    if args[:1] == ['--watch'] and len(args) <= 2:
        try:
            every = float(args[1]) if len(args) > 1 else 10
            if not 1 <= every <= 3600:
                raise ValueError
        except ValueError:
            sys.exit('--watch takes the seconds between redraws (1 to 3600)')
        try:
            while True:
                text = render(*collect()) + limits()
                print('\x1b[2J\x1b[H' * sys.stdout.isatty() + text, flush=True)
                time.sleep(every)
        except KeyboardInterrupt:
            return
    if args:
        sys.exit(__doc__)
    print(render(*collect()) + limits())


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main(sys.argv[1:])
