"""Report the per-game Stage A/B subphase timings in main's work/build-times.jsonl (buildslots.stage_done).

Usage: build_times.py [--game ds1|ds2] [--stage A|B|A-partial] [--last N] [--workers N] [--tree NAME] [--log PATH]
                      [--by-reason]
       build_times.py --selftest

For each game and stage: the number of builds read (the newest --last, default 10), then each phase's median, min and
max seconds, its share of the median total and the newest build's value, slowest first. Phases of one build add up to
its total; `pool-wait` is the time queued for a machine-wide pool slot. Only completed stages are logged. The numbers
are wall time on a shared machine: compare medians, and filter by --workers (the commit cap changes the pool size)
before calling a change faster.

--by-reason: per game and stage, the count and hours of every matching build (no --last) by the row's `reason`
(partialstage.reason: gate, partial, main, full-flag, no-verify-scenario; direct/install: extract() called
outside the build scripts; unrecorded: rows older than the field, 2026-12-19).
"""
import argparse, json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildslots


def read(path):
    """The log's records, oldest first; unreadable lines are skipped."""
    out = []
    try:
        f = open(path, encoding='utf-8', errors='replace')
    except FileNotFoundError:
        return out
    with f:
        for line in f:
            try:
                r = json.loads(line)
                r['game'], r['stage'], r['time'], r['workers'], r['total'] + 0, r['phases'].items()
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            out.append(r)
    return out


def report(recs, last=10):
    """Report lines: one table per (game, stage)."""
    groups = {}
    for r in recs:
        groups.setdefault((r['game'], r['stage']), []).append(r)
    out = []
    for (game, stage), rs in sorted(groups.items()):
        rs = rs[-last:]
        new = rs[-1]
        total = statistics.median(r['total'] for r in rs)
        workers = ', '.join(map(str, sorted({r['workers'] for r in rs})))
        out.append(f'{game} Stage {stage}: {len(rs)} builds, {rs[0]["time"]} to {new["time"]}, workers {workers}')
        out.append(f'  {"phase":<24}{"median":>8}{"share":>7}{"min":>8}{"max":>8}{"newest":>8}')
        rows = [('total', [r['total'] for r in rs], new['total'])]
        names = {p for r in rs for p in r['phases']}
        phases = [(p, [r['phases'].get(p, 0.0) for r in rs], new['phases'].get(p, 0.0)) for p in names]
        rows += sorted(phases, key=lambda x: (-statistics.median(x[1]), x[0]))
        for name, v, n in rows:
            m = statistics.median(v)
            out.append(f'  {name:<24}{m:>8.1f}{m / total if total else 0:>7.0%}{min(v):>8.1f}{max(v):>8.1f}{n:>8.1f}')
    return out


def by_reason(recs):
    """Report lines: per (game, stage), each reason's build count and hours, most hours first."""
    groups = {}
    for r in recs:
        g = groups.setdefault((r['game'], r['stage']), {})
        n, s = g.get(r.get('reason', 'unrecorded'), (0, 0.0))
        g[r.get('reason', 'unrecorded')] = (n + 1, s + r['total'])
    out = []
    for (game, stage), g in sorted(groups.items()):
        n, s = sum(v[0] for v in g.values()), sum(v[1] for v in g.values())
        out.append(f'{game} Stage {stage}: {n} builds, {s / 3600:.1f} h')
        out.append(f'  {"reason":<24}{"builds":>8}{"hours":>8}{"share":>7}')
        for k, (c, h) in sorted(g.items(), key=lambda kv: (-kv[1][1], kv[0])):
            out.append(f'  {k:<24}{c:>8}{h / 3600:>8.2f}{h / s if s else 0:>7.0%}')
    return out


def selftest():
    import contextlib, io, tempfile
    now = [0.0]
    t = buildslots.StageTimer('ds1', 'A', clock=lambda: now[0])
    for name, sec in (('art', 2), ('actors', 3), ('art', 4), ('dialogs', 10)):   # art resumes: 2 + 4
        t.phase(name)
        now[0] += sec
    t.waited(6)                                           # 6 of the 10 s were a slot wait
    now[0] += 1
    r = t.record()
    assert r['phases'] == {'art': 6, 'actors': 3, 'pool-wait': 6, 'dialogs': 5}, r
    assert r['total'] == 20, r
    buildslots.phase('x'), buildslots.pool_opened(4, 1), buildslots.stage_done()   # no stage running: no-ops
    old = buildslots.TIMES
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as said:
        buildslots.TIMES = os.path.join(d, 'work', 'times.jsonl')
        try:
            buildslots.stage_start('ds2', 'B', 'merge')    # never finished: logs nothing
            buildslots.stage_start('ds1', 'A', 'ui-art', reason='gate', regions=None)
            buildslots.stage_done()
            for workers in (1, 8):
                buildslots.stage_start('ds2', 'B', 'merge')
                buildslots.pool_opened(workers, 0.0)
                buildslots.stage_done()
            with open(buildslots.TIMES, 'a') as f:
                f.write('broken\n{}\n[]\n')
            recs = read(buildslots.TIMES)
        finally:
            buildslots.TIMES = old
    assert [(x['game'], x['stage'], x['workers']) for x in recs] == [('ds1', 'A', 1), ('ds2', 'B', 1), ('ds2', 'B', 8)], recs
    assert recs[0]['reason'] == 'gate' and 'regions' not in recs[0] and 'reason' not in recs[1], recs
    recs = recs[1:]
    assert said.getvalue().count('timing: ds2 Stage B') == 2
    lines = by_reason([dict(r, game='ds1', stage='A', total=t, **({'reason': k} if k else {})) for t, k in
                       ((3600, 'gate'), (1800, 'partial'), (5400, 'gate'), (360, None))])
    assert lines[0] == 'ds1 Stage A: 4 builds, 3.1 h', lines
    assert [x.split() for x in lines[2:]] == [['gate', '2', '2.50', '81%'], ['partial', '1', '0.50', '16%'],
                                             ['unrecorded', '1', '0.10', '3%']], lines
    lines = report([dict(r, total=s, phases={'a': s - 1, 'b': 1}) for s in (10, 30, 20)], last=2)
    assert lines[0].startswith('ds1 Stage A: 2 builds') and lines[2].split() == \
        ['total', '25.0', '100%', '20.0', '30.0', '20.0'], lines
    assert [x.split()[0] for x in lines[3:]] == ['a', 'b'], lines
    print('build_times selftest: ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--game')
    ap.add_argument('--stage')
    ap.add_argument('--last', type=int, default=10)
    ap.add_argument('--workers', type=int)
    ap.add_argument('--tree', help="worktree folder name (main's is the checkout folder's)")
    ap.add_argument('--log', default=buildslots.TIMES)
    ap.add_argument('--by-reason', action='store_true', help='count and hours per Stage A reason')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.last < 1:
        ap.error('--last must be at least 1')
    rows = read(a.log)
    if a.by_reason and a.stage in ('A', 'A-partial'):
        for row in rows:
            row['stage'] = row['stage'].partition('@')[0]
    recs = [r for r in rows if all(want is None or r.get(k) == want for k, want in
                                          (('game', a.game), ('stage', a.stage), ('workers', a.workers), ('tree', a.tree)))]
    print('\n'.join((by_reason(recs) if a.by_reason else report(recs, a.last))) if recs
          else f'{a.log}: no matching builds')


if __name__ == '__main__':
    main()
