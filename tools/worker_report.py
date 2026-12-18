r"""How the unattended workers do over time: task duration, retries, verification results, build time, model usage.

  .venv/Scripts/python.exe tools/worker_report.py                the last 14 days, one row per day
  .venv/Scripts/python.exe tools/worker_report.py --by week      one row per ISO week (named by its Monday)
  ... --last N       the newest N periods (0: all)      --since YYYY-MM-DD
  ... --json         the same rows for a script         --selftest

Read-only on its sources, all in the main checkout, so it works from any worktree:
- work/worker-logs/summary.log: one line per ended session or gate (workers.py): label, minutes, turns, dollars, task.
- the session logs it names: the models, their tokens and dollars (the last `result` event's `modelUsage`), and the
  task of a session that ended without a report. Read once, then kept in work/progress/worker-sessions.json.
- work/build-times.jsonl: completed build stages of every worktree, interactive sessions' too (build_times.py).

What the columns mean:
- A task is finished when its verifier run merged it, or, before the first verifier run in the log, when its worker
  said done (it merged itself then). Its row is the day it finished. Later `done`s without a verdict are not counted.
- `work`: minutes of its worker, gate and verifier runs added up; `elapsed`: first start to merge, so also the waits
  for the next worker and for the user's answer. Both are wall time: queueing for a build slot counts.
- A rerun is a worker session on a task that already had one; its cause is what ended the attempt before it.
  `retried` is the share of finished tasks that needed one, leaving out the causes `NEEDS-USER` (the user's answer is
  being worked) and `PARKED` (the user stopped the workers): nothing had gone wrong there.
- `1st pass`: the share of tasks whose first verdict was a pass. `refused`: the verifier passed it but finish did not
  merge it (a conflict, a missing receipt); that counts as a pass of the verifier.
- A session killed with its supervisor has no line in summary.log and is missing everywhere here.
- Dollars are list prices; Gemini reports none.
"""
import argparse
import collections
import datetime
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_times  # noqa: E402
import buildslots  # noqa: E402
import codex_limits  # noqa: E402
import paths  # noqa: E402

LOGS = os.path.join(paths.MAIN, 'work', 'worker-logs')
CACHE = os.path.join(paths.MAIN, 'work', 'progress', 'worker-sessions.json')
TAIL = 256 * 1024
WORKER = {'DONE', 'OK', 'NEEDS-USER', 'FAILED', 'PARKED', 'ERROR', 'RATE-LIMIT', 'NO-SUMMARY', 'INVALID-RESULT',
          'INFRA-ERROR', 'IN-PROGRESS', 'NO-TASK'}
VERIFIER = {'VERIFIED': 'pass', 'GATE-RETRY': 'pass', 'FINISH-REFUSED': 'refused', 'VERIFY-FAIL': 'fail',
            'VERIFY-NEEDS-USER': 'fail', 'VERIFY-ERROR': 'none'}
GATE = {'GATE-PASSED': 'pass', 'GATE-FAILED': 'fail'}
LINE = re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) w\d+ ([A-Z][A-Z-]+|ok)\??'
                  r'(?: ([a-z0-9][\w.-]*))? ([\d.]+) min\b(.*)')
SLUG = re.compile(r': slug: ([a-z0-9][\w.-]*)')
RESUMED = ('NEEDS-USER', 'PARKED')
CLAIM = re.compile(r'(?:\\n|")(?:CLAIMED|RESUME) ([a-z0-9][\w.-]*)')      # in the raw JSON: a line of the output
LOG = re.compile(r'([\w.-]+\.(?:jsonl|json|log))\)?\s*$')


def read_summary(path):
    """Every ended session and gate of summary.log, in order: {end, role, label, result, slug, min, usd, log}."""
    out = []
    try:
        f = open(path, encoding='utf-8', errors='replace')
    except OSError:
        return out
    with f:
        for line in f:
            m = LINE.match(line)
            if not m:
                continue
            at, label, slug, mins, rest = m.groups()
            label = label.upper()
            head = re.split(r': ', rest, maxsplit=1)[0]
            if label in WORKER:
                role, result = 'worker', label
                named = SLUG.search(rest)
                slug = named and named[1]
                slug = None if slug in ('none', 'n') else slug
            elif label in VERIFIER:
                role, result = 'verifier', VERIFIER[label]
                if 'the verifier passed it, but session.py finish refused' in rest:     # before FINISH-REFUSED existed
                    result = 'refused'
            elif label in GATE:
                role, result = 'gate', GATE[label]
            else:
                continue
            usd = re.search(r'\$([\d.]+\d)', head)
            log = LOG.search(line)
            out.append({'end': datetime.datetime.strptime(at, '%Y-%m-%d %H:%M:%S'), 'role': role, 'label': label,
                        'result': result, 'slug': slug, 'min': float(mins), 'usd': float(usd[1]) if usd else None,
                        'log': log and log[1]})
    return out


def read_log(path):
    """{'models': {model: {usd, in, cached, out}}, 'slug'} of one session log; in = every input token, cached ones too."""
    def events(text):
        for line in text.splitlines():
            if line.startswith('{'):
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if isinstance(e, dict):
                    yield e

    def usage(text):
        models, codex = {}, None
        for e in events(text):
            if e.get('type') == 'result' and e.get('modelUsage'):       # cumulative: the last one counts
                models = {name: {'usd': u.get('costUSD') or 0, 'cached': u.get('cacheReadInputTokens') or 0,
                                 'in': sum(u.get(k) or 0 for k in ('inputTokens', 'cacheReadInputTokens',
                                                                  'cacheCreationInputTokens')),
                                 'out': u.get('outputTokens') or 0} for name, u in e['modelUsage'].items()}
            elif e.get('type') == 'turn.completed' and e.get('usage'):
                u = e['usage']
                codex = {'usd': 0, 'in': u.get('input_tokens') or 0, 'cached': u.get('cached_input_tokens') or 0,
                         'out': u.get('output_tokens') or 0}
            elif e.get('type') == 'dsport.usage' and codex:
                codex['usd'] = e.get('standard_usd') or 0
            elif e.get('event') == 'result' and isinstance(e.get('result'), dict):
                u = e['result'].get('usage') or {}
                models = {'gemini': {'usd': 0, 'cached': 0, 'in': u.get('input_tokens') or 0,
                                     'out': u.get('output_tokens') or 0}}
        return models or ({codex_limits.MODEL: codex} if codex else {})

    with open(path, 'rb') as f:
        size = f.seek(0, os.SEEK_END)
        f.seek(max(0, size - TAIL))
        models = usage(f.read().decode('utf-8', 'replace'))
        slug = None
        if not models or not path.endswith('-verify.jsonl'):
            f.seek(0)
            text = f.read().decode('utf-8', 'replace')
            models = models or usage(text)
            m = CLAIM.search(text)
            slug = m and m[1]
    return {'models': models, 'slug': slug}


def add_usage(recs, logs=LOGS, cache=CACHE):
    """Give every session record its `models`, and the slug and dollars its summary line lacks."""
    try:
        with open(cache, encoding='utf-8') as f:
            known = json.load(f)
    except (OSError, ValueError):
        known = {}
    new = False
    for r in recs:
        r['models'] = {}
        if r['role'] == 'gate' or not r['log']:
            continue
        if r['log'] not in known:
            try:
                known[r['log']] = read_log(os.path.join(logs, r['log']))
            except OSError:
                continue
            new = True
        got = known[r['log']]
        r['models'] = got['models']
        r['slug'] = r['slug'] or (got['slug'] if r['label'] != 'NO-TASK' else None)
        if r['usd'] is None and any(m['usd'] for m in r['models'].values()):
            r['usd'] = sum(m['usd'] for m in r['models'].values())
    if new:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        tmp = f'{cache}.{os.getpid()}.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(known, f)
        os.replace(tmp, cache)
    return recs


def tasks(recs):
    """(finished tasks, reruns). A task: {slug, end, work, elapsed, usd, sessions, retries}; a rerun: (end, cause)."""
    # the first gate or verifier run started right after its worker's done line (a minute covers the rounding)
    verified_since = min((r['end'] - datetime.timedelta(minutes=r['min'] + 1) for r in recs if r['role'] != 'worker'),
                         default=datetime.datetime.max)
    runs, done, reruns = collections.defaultdict(list), [], []
    for r in recs:
        if not r['slug'] or r['label'] == 'NO-TASK':
            continue
        run = runs[r['slug']]
        if r['role'] == 'worker' and any(x['role'] == 'worker' for x in run):
            r['cause'] = run[-1]['label']
            reruns.append((r['end'], r['cause']))
        run.append(r)
        merged = r['result'] == 'pass' if r['role'] == 'verifier' else \
            r['label'] in ('DONE', 'OK') and r['end'] < verified_since
        if merged:
            start = run[0]['end'] - datetime.timedelta(minutes=run[0]['min'])
            priced = [x['usd'] for x in run if x['usd'] is not None]
            done.append({'slug': r['slug'], 'end': r['end'], 'work': sum(x['min'] for x in run),
                         'elapsed': (r['end'] - start).total_seconds() / 60, 'usd': sum(priced) if priced else None,
                         'sessions': sum(x['role'] == 'worker' for x in run),
                         'retries': sum(x.get('cause', 'PARKED') not in RESUMED for x in run)})
            del runs[r['slug']]             # claimed again later: a new piece of work
    return done, reruns


def period(when, by='day'):
    day = when.date()
    return (day - datetime.timedelta(days=day.weekday()) if by == 'week' else day).isoformat()


def median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 2) if values else None


def p90(values):
    values = sorted(values)
    return round(values[max(0, -(-len(values) * 9 // 10) - 1)], 2) if values else None


def percent(part, whole):
    return round(100 * part / whole) if whole else None


def trends(recs, builds, by='day'):
    """One dict per period that saw any session or build, oldest first."""
    done, reruns = tasks(recs)
    seen, firsts = set(), []                # the first verdict on each task
    for r in recs:
        if r['role'] == 'verifier' and r['result'] != 'none' and r['slug'] not in seen:
            seen.add(r['slug'])
            firsts.append(r)
    groups = collections.defaultdict(lambda: collections.defaultdict(list))
    for kind, rows in (('recs', recs), ('done', done), ('firsts', firsts)):
        for r in rows:
            groups[period(r['end'], by)][kind].append(r)
    for end, cause in reruns:
        groups[period(end, by)]['reruns'].append(cause)
    for b in builds:
        try:
            groups[period(datetime.datetime.fromisoformat(b['time']), by)]['builds'].append(b)
        except (TypeError, ValueError):
            continue
    out = []
    for name in sorted(groups):
        g = groups[name]
        done, sessions = g['done'], [r for r in g['recs'] if r['role'] != 'gate' and r['label'] != 'NO-TASK']
        verdicts = collections.Counter(r['result'] for r in g['recs'] if r['role'] == 'verifier')
        gates = collections.Counter(r['result'] for r in g['recs'] if r['role'] == 'gate')
        stages, models = collections.defaultdict(list), {}
        for b in g['builds']:
            stages[f'{b["game"]} {b["stage"]}'].append(b['total'] / 60)
        for r in sessions:
            for model, u in r['models'].items():
                m = models.setdefault(model, {'worker': 0, 'verifier': 0, 'usd': 0, 'in': 0, 'cached': 0, 'out': 0})
                m[r['role']] += 1
                for k in ('usd', 'in', 'cached', 'out'):
                    m[k] += u[k]
        out.append({
            'period': name,
            'sessions': len(sessions), 'usd': round(sum(r['usd'] or 0 for r in sessions), 2),
            'finished': len(done), 'work': median(t['work'] for t in done), 'work_p90': p90([t['work'] for t in done]),
            'elapsed': median(t['elapsed'] for t in done), 'usd_task': median(t['usd'] for t in done),
            'retried': percent(sum(t['retries'] > 0 for t in done), len(done)),
            'retried_tasks': sum(t['retries'] > 0 for t in done),
            'reruns': dict(collections.Counter(g['reruns']).most_common()),
            'verdicts': {k: verdicts[k] for k in ('pass', 'refused', 'fail', 'none')},
            'first': len(g['firsts']), 'first_pass': percent(sum(r['result'] != 'fail' for r in g['firsts']),
                                                             len(g['firsts'])),
            'gates': {k: gates[k] for k in ('pass', 'fail')},
            'builds': {k: {'n': len(v), 'median': median(v), 'total': round(sum(v), 1)}
                       for k, v in sorted(stages.items())},
            'models': dict(sorted(models.items(), key=lambda kv: (-kv[1]['usd'], kv[0])))})
    return out


def collect(by='day'):
    """trends() of the main checkout's logs."""
    recs = add_usage(read_summary(os.path.join(LOGS, 'summary.log')))
    return trends(recs, build_times.read(buildslots.TIMES), by)


def grid(title, head, rows):
    if not rows:
        return [title, '  nothing recorded', '']
    rows = [['-' if c is None else str(c) for c in r] for r in rows]
    width = [max(len(r[i]) for r in [head] + rows) for i in range(len(head))]
    return [title] + ['  ' + '  '.join(c.ljust(w) if i == 0 else c.rjust(w) for i, (c, w) in enumerate(zip(r, width)))
                      for r in [head] + rows] + ['']


def render(rows):
    num = lambda v, spec='.0f', unit='': None if v is None else f'{v:{spec}}{unit}'
    out = grid('Finished tasks (minutes: median, work also 90th percentile)',
               ['period', 'finished', 'work', 'p90', 'elapsed', '$/task', 'retried'],
               [[r['period'], r['finished'], num(r['work']), num(r['work_p90']), num(r['elapsed']),
                 num(r['usd_task'], '.2f'), num(r['retried'], unit='%')] for r in rows])
    out += grid('Verifier and gate runs', ['period', 'pass', 'refused', 'fail', 'no verdict', '1st pass', 'of tasks',
                                           'gate ok', 'gate fail'],
                [[r['period'], *r['verdicts'].values(), num(r['first_pass'], unit='%'), r['first'],
                  *r['gates'].values()] for r in rows if any(r['verdicts'].values()) or any(r['gates'].values())])
    causes = sum((collections.Counter(r['reruns']) for r in rows), collections.Counter())
    names = [c for c, _ in causes.most_common()]
    out += grid('Worker reruns by what ended the attempt before', ['period', 'all'] + names,
                [[r['period'], sum(r['reruns'].values())] + [r['reruns'].get(c, 0) for c in names]
                 for r in rows if r['reruns']])
    out += grid('Completed builds (minutes, all worktrees)', ['period', 'stage', 'builds', 'median', 'total'],
                [[r['period'], k, b['n'], num(b['median'], '.1f'), num(b['total'])]
                 for r in rows for k, b in r['builds'].items()])
    out += grid('Models', ['period', 'model', 'worker', 'verifier', '$', '$/session', 'M in', 'cached', 'k out'],
                [[r['period'], k, m['worker'], m['verifier'], num(m['usd'], '.2f'),
                  num(m['usd'] / (m['worker'] + m['verifier']), '.2f'), num(m['in'] / 1e6, '.1f'),
                  num(percent(m['cached'], m['in']), unit='%'), num(m['out'] / 1e3)]
                 for r in rows for k, m in r['models'].items()])
    return out[:-1]


def selftest():
    import tempfile
    tail = r'  (D:\x\work\worker-logs\%s)'
    lines = [
        '2026-12-01 10:00:00 starting 1 worker(s)',
        '2026-12-01 10:10:00 w1 DONE 10.0 min, 5 turns, $1.00: slug: old | outcome: done | why: $9 min' + tail % 'a.jsonl',
        '2026-12-02 10:00:00 w1 DONE 30.0 min, 5 turns, $2.00: slug: t | outcome: done' + tail % 'b.jsonl',
        '2026-12-02 10:05:00 w1 GATE-PASSED t 5.0 min' + tail % 'b-gate.log',
        '2026-12-02 10:10:00 w1 VERIFY-FAIL t 5.0 min, 3 turns, $0.50: bad' + tail % 'b-verify.jsonl',
        '2026-12-02 11:00:00 w1 PARKED? 20.0 min, 4 turns: no report' + tail % 'c.jsonl',
        '2026-12-02 12:00:00 w2 DONE 10.0 min, 4 turns, codex tokens (9 input), ~$0.250000 Standard list price: slug: t '
        '| outcome: done' + tail % 'd.jsonl',
        '2026-12-02 12:10:00 w2 VERIFIED t 10.0 min, 4 turns, gemini 12 tokens: merged' + tail % 'd-verify.jsonl',
        '2026-12-02 13:00:00 w2 NEEDS-USER 1.0 min, 4 turns, $0.10: slug: q | outcome: needs-user' + tail % 'gone.jsonl',
        '2026-12-08 13:00:00 w2 DONE 1.0 min, 4 turns, $0.10: slug: q | outcome: done' + tail % 'gone.jsonl',
        '2026-12-08 13:01:00 w2 VERIFY-FAIL q 1.0 min, 4 turns, $0.10: the verifier passed it, but session.py finish '
        'refused: x' + tail % 'gone.jsonl',
        '2026-12-08 13:02:00 w2 VERIFIED q 1.0 min, 4 turns, $0.10: merged' + tail % 'gone.jsonl',
        '2026-12-08 14:00:00 w2 NO-TASK 1.0 min, 4 turns, $0.10: slug: none | outcome: NO TASK' + tail % 'gone.jsonl',
        '2026-12-08 14:10:00 w2 DONE 1.0 min, 4 turns, $0.10: slug: waiting | outcome: done' + tail % 'gone.jsonl']
    usage = lambda usd: {'type': 'result', 'modelUsage': {'opus': {
        'costUSD': usd, 'inputTokens': 1, 'cacheReadInputTokens': 8, 'cacheCreationInputTokens': 1, 'outputTokens': 2}}}
    logs = {
        'a.jsonl': [usage(1)], 'b.jsonl': [usage(1), usage(2)], 'b-verify.jsonl': [usage(.5)],
        'c.jsonl': [{'type': 'user', 'text': 'CLAIMED t: x'}, usage(3)],
        'd.jsonl': [{'type': 'turn.completed', 'usage': {'input_tokens': 9, 'output_tokens': 1}},
                    {'type': 'dsport.usage', 'standard_usd': .25}],
        'd-verify.jsonl': [{'event': 'result', 'result': {'usage': {'input_tokens': 11, 'output_tokens': 1}}}]}
    with tempfile.TemporaryDirectory() as d:
        for name, events in logs.items():
            with open(os.path.join(d, name), 'w', encoding='utf-8') as f:
                f.write('\n'.join(map(json.dumps, events)) + '\n{broken\n')
        with open(os.path.join(d, 'summary.log'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        cache = os.path.join(d, 'out', 'cache.json')
        read = lambda: add_usage(read_summary(os.path.join(d, 'summary.log')), d, cache)
        recs = read()
        os.remove(os.path.join(d, 'b.jsonl'))               # a deleted log keeps its usage
        assert read() == recs
    assert len(recs) == 13, len(recs)
    # the supervisor claims now, so a session log has no CLAIMED line: workers.py writes the slug in the summary line
    claimed = [
        '2026-12-17 10:00:00 w1 ERROR 3 min, exit 1, no JSON result: slug: e | see' + tail % 'e.jsonl',
        '2026-12-17 10:10:00 w1 NO-SUMMARY 5.0 min, 4 turns, $0.75: slug: ns | I stopped' + tail % 'n.jsonl',
        '2026-12-17 10:20:00 w1 INVALID-RESULT 5.0 min, 4 turns, $0.75: slug: i | [no outcome] slug: i' + tail % 'i.jsonl']
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'e.jsonl'), 'w', encoding='utf-8') as f:
            f.write(json.dumps(usage(2)) + '\n')
        with open(os.path.join(d, 'summary.log'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(claimed) + '\n')
        got = add_usage(read_summary(os.path.join(d, 'summary.log')), d, os.path.join(d, 'cache.json'))
    assert [(r['label'], r['slug'], r['usd']) for r in got] == \
        [('ERROR', 'e', 2), ('NO-SUMMARY', 'ns', .75), ('INVALID-RESULT', 'i', .75)], got
    build = lambda day, total: {'time': f'{day}T10:00:00', 'game': 'ds1', 'stage': 'A', 'total': total}
    builds = [build('2026-12-02', 60), build('2026-12-02', 180), dict(build('x', 1))]
    one, two, three = trends(recs, builds)
    assert (one['finished'], one['work'], one['usd_task'], one['first_pass']) == (1, 10, 1, None), one
    assert (two['finished'], two['work'], two['elapsed'], two['usd_task']) == (1, 80, 160, 5.75), two
    assert (two['retried'], two['reruns']) == (100, {'VERIFY-FAIL': 1, 'PARKED': 1}), two
    assert two['verdicts'] == {'pass': 1, 'refused': 0, 'fail': 1, 'none': 0} and two['first_pass'] == 0, two
    assert two['gates'] == {'pass': 1, 'fail': 0} and two['builds'] == {'ds1 A': {'n': 2, 'median': 2, 'total': 4}}, two
    assert two['models']['opus'] == {'worker': 2, 'verifier': 1, 'usd': 5.5, 'in': 30, 'cached': 24, 'out': 6}, two
    assert two['models'][codex_limits.MODEL]['usd'] == .25 and two['models']['gemini']['in'] == 11, two
    assert (three['finished'], three['retried'], three['reruns'], three['sessions']) == \
        (1, 0, {'NEEDS-USER': 1}, 4), three
    assert three['verdicts']['refused'] == 1 and three['first_pass'] == 100, three
    weeks = trends(recs, builds, 'week')
    assert [(w['period'], w['finished']) for w in weeks] == [('2026-11-30', 2), ('2026-12-07', 1)], weeks
    text = '\n'.join(render([one, two, three]))
    assert '2026-12-02         1    80   80      160    5.75     100%' in text, text
    assert render([]) and p90(range(1, 11)) == 9 and p90([5]) == 5
    print('worker_report selftest: ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--by', choices=('day', 'week'), default='day')
    ap.add_argument('--last', type=int, default=14, help='the newest N periods (0: all)')
    ap.add_argument('--since', type=datetime.date.fromisoformat, help='YYYY-MM-DD')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.last < 0:
        ap.error('--last must not be negative')
    rows = collect(a.by)
    if a.since:                             # the week the date falls in, whole
        first = period(datetime.datetime.combine(a.since, datetime.time()), a.by)
        rows = [r for r in rows if r['period'] >= first]
    rows = rows[-a.last:] if a.last else rows
    print(json.dumps(rows, indent=1) if a.json else '\n'.join(render(rows)))


if __name__ == '__main__':
    main()
