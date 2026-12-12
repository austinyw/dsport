"""Summarise build-pool slot waits from main's work/build-pool.log (buildslots.py; build-pool-wait-log, 2026-12-11).

Usage: pool_waits.py [--hours N] [--log PATH]   (default: the last 24 hours)

Prints the pools opened, how many waited for a slot, total and longest wait, serial fallbacks (no slot within
buildslots.WAIT_MIN) and commit-cap hand-backs, then the builds (one process) whose pools spanned more than an hour
from their first wait or take to their last release. A worker session waiting on such a build makes no model call
for that long, so its 1-hour prompt cache goes cold and its next call re-writes the whole context.
"""
import argparse, collections, datetime, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildslots


def read(path, since):
    rows = []
    try:
        f = open(path, encoding='utf-8')
    except FileNotFoundError:
        return rows
    with f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) != 6:
                continue
            try:
                t = datetime.datetime.fromisoformat(p[0])
            except ValueError:
                continue
            if t >= since:
                rows.append((t, p[1], p[2], p[3], p[4], float(p[5]) if p[5] else 0.0))
    return rows


def summary(rows, hour_min=60):
    """Report lines for rows (time, pid, pool, event, slot, waited)."""
    ev = collections.Counter(r[3] for r in rows)
    waited = [r[5] for r in rows if r[3] in ('take', 'serial') and r[5] >= 0.05]
    out = [f'{ev["take"] + ev["serial"]} pools opened ({ev["take"]} with a slot, {ev["serial"]} serial after '
           f'{buildslots.WAIT_MIN} min without one), {ev["cap"]} slots handed back by the commit cap',
           f'{ev["wait"]} pools waited for a slot: {sum(waited):.1f} min in all, longest '
           f'{max(waited, default=0):.1f} min']
    spans = {}
    for t, pid, pool, e, _, _ in rows:
        a, b, pools = spans.get(pid, (t, t, set()))
        pools.add(pool)
        spans[pid] = (min(a, t), max(b, t), pools)
    long = sorted(((b - a).total_seconds() / 60, pid, sorted(p)) for pid, (a, b, p) in spans.items()
                  if (b - a).total_seconds() > hour_min * 60)
    out.append(f'{len(long)} of {len(spans)} builds spanned over {hour_min} min from first wait/take to last release'
               + ''.join(f'\n  pid {pid}: {m:.0f} min ({", ".join(p)})' for m, pid, p in reversed(long)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--hours', type=float, default=24)
    ap.add_argument('--log', default=buildslots.LOG)
    a = ap.parse_args()
    since = datetime.datetime.now() - datetime.timedelta(hours=a.hours)
    rows = read(a.log, since)
    print(f'{a.log}: {len(rows)} events in the last {a.hours:g} h')
    if rows:
        print('\n'.join(summary(rows)))


if __name__ == '__main__':
    main()
