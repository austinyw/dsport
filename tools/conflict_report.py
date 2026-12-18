"""Claim waits, merge conflicts and their cost per day (claim-conflict-metrics).

Measures the trade claims-allow-overlap made: a ready task waiting for a held file against a merge conflict and
the re-gate it costs. Reads, in the main checkout's work/worker-logs/:
- claims.log (session.py, from 2026-12-18): BLOCKED (a ready task refused for a holder's files; every start
  logs it, at most once per 5 min), SHARED (a claim made sharing files), GATE-MERGED / GATE-CONFLICT (the gate
  merged a moved main into the branch, or hit a conflict and stopped).
- summary.log (workers.py): FINISH-REFUSED lines with `REFUSED conflict <file>` / `merge conflict in <files>`,
  and every session and gate line after them (minutes, $) up to the task's final merge (VERIFIED or MERGED).

Columns per day:
  blocked   minutes ready tasks waited on a held file (gaps between BLOCKED sightings of one task and holder up
            to GAP_MIN; a lone sighting counts 5 min)
  shared    claims made sharing a file with a holder
  gmerge    gates that merged a moved main cleanly;  gconfl: gates stopped by a conflict
  refused   finishes refused for a merge conflict (one task can be refused more than once)
  wait/sess/$  for each task first refused that day: wall minutes from that refusal to its final merge, the
            session and gate minutes and the $ spent in between (`open` = not merged yet; counted so far)

Usage: conflict_report.py [--days N] [--logs DIR] | --selftest
"""
import collections, datetime, os, re, sys

import paths
import worker_report

LOGS = os.path.join(paths.MAIN, 'work', 'worker-logs')
GAP_MIN = 30          # sightings further apart than this are separate waits
LONE_MIN = 5          # session.BLOCKED_EVERY_MIN: what one sighting stands for
STAMP = '%Y-%m-%d %H:%M:%S'
CLAIM_LINE = re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (BLOCKED|SHARED|GATE-MERGED|GATE-CONFLICT) (\S+) (\S+) (\S+)')
SUMMARY_LINE = re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) w\d+ ([A-Z][A-Z-]+) ([a-z0-9][\w.-]*) (.*)')
CONFLICT_FILES = (re.compile(r'REFUSED conflict (\S+)'), re.compile(r'merge conflict in (.+?): aborted'))
MERGED = ('VERIFIED', 'MERGED')


def read_claims(path):
    out = []
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                m = CLAIM_LINE.match(line)
                if m:
                    at, kind, slug, other, ps = m.groups()
                    out.append((datetime.datetime.strptime(at, STAMP), kind, slug, other,
                                [] if ps == '-' else ps.split(',')))
    except OSError:
        pass
    return out


def read_refusals(path):
    """(time, slug, files) per finish refused for a merge conflict, and (time, slug) per final merge."""
    refused, merged = [], []
    try:
        f = open(path, encoding='utf-8', errors='replace')
    except OSError:
        return refused, merged
    with f:
        for line in f:
            m = SUMMARY_LINE.match(line)
            if not m:
                continue
            at, label, slug, rest = m.groups()
            at = datetime.datetime.strptime(at, STAMP)
            if label == 'FINISH-REFUSED':
                files = set(CONFLICT_FILES[0].findall(rest))
                for group in CONFLICT_FILES[1].findall(rest):
                    files.update(x.strip() for x in group.split(','))
                if files:
                    refused.append((at, slug, sorted(files)))
            elif label in MERGED and re.search(r'\bmerged\b', rest):
                merged.append((at, slug))
    return refused, merged


def blocked_minutes(events):
    """{(day, slug, holder): minutes} from the BLOCKED sightings."""
    seen = collections.defaultdict(list)
    for at, kind, slug, other, _ in events:
        if kind == 'BLOCKED':
            seen[slug, other].append(at)
    out = collections.Counter()
    for (slug, holder), times in seen.items():
        times.sort()
        for a, b in zip(times, times[1:] + [None]):
            gap = (b - a).total_seconds() / 60 if b else None
            out[a.date(), slug, holder] += gap if gap is not None and gap <= GAP_MIN else LONE_MIN
    return out


def chains(refused, merged, sessions):
    """One per task and refusal run: {day, slug, refusals, wait, sess, usd, open} from its first conflict refusal
    to the next final merge of that task."""
    out, by_slug = [], collections.defaultdict(list)
    for at, slug, _ in sorted(refused):
        by_slug[slug].append(at)
    for slug, times in by_slug.items():
        ends = sorted(at for at, s in merged if s == slug)
        while times:
            t0 = times[0]
            end = next((e for e in ends if e >= t0), None)
            run = [t for t in times if end is None or t <= end]
            times = times[len(run):]
            stop = end or datetime.datetime.max
            spent = [r for r in sessions if r['slug'] == slug and t0 < r['end'] <= stop]
            last = end or max([t0] + [r['end'] for r in spent])
            out.append({'day': t0.date(), 'slug': slug, 'refusals': len(run), 'open': end is None,
                        'wait': (last - t0).total_seconds() / 60, 'sess': sum(r['min'] for r in spent),
                        'usd': sum(r['usd'] or 0 for r in spent)})
    return out


def report(logs, days=None, today=None):
    events = read_claims(os.path.join(logs, 'claims.log'))
    refused, merged = read_refusals(os.path.join(logs, 'summary.log'))
    sessions = worker_report.read_summary(os.path.join(logs, 'summary.log'))
    blocked = blocked_minutes(events)
    runs = chains(refused, merged, sessions)
    first = (today or datetime.date.today()) - datetime.timedelta(days=days - 1) if days else datetime.date.min
    keep = lambda d: d >= first
    day_rows = collections.defaultdict(lambda: collections.Counter())
    for (d, _, _), m in blocked.items():
        day_rows[d]['blocked'] += m
    column = {'SHARED': 'shared', 'GATE-MERGED': 'gmerge', 'GATE-CONFLICT': 'gconfl'}
    for at, kind, *_ in events:
        if kind in column:
            day_rows[at.date()][column[kind]] += 1
    files = collections.Counter()
    for at, _, fs in refused:
        day_rows[at.date()]['refused'] += 1
        if keep(at.date()):
            files.update(fs)
    for c in runs:
        r = day_rows[c['day']]
        r['wait'] += c['wait']; r['sess'] += c['sess']; r['usd'] += c['usd']; r['open'] += c['open']
    lines = [f'{"day":10}  {"blocked":>7} {"shared":>6} {"gmerge":>6} {"gconfl":>6} {"refused":>7} '
             f'{"wait":>6} {"sess":>6} {"$":>7}']
    total = collections.Counter()
    for d in sorted(x for x in day_rows if keep(x)):
        r = day_rows[d]
        total.update(r)
        lines.append(row(str(d), r))
    if len(lines) > 2:
        lines.append(row('total', total))
    if len(lines) == 1:
        lines.append('(no claim waits or conflict refusals in the period)')
    lines.append('')
    if files:
        lines.append('refused for: ' + ', '.join(f'{f} {n}' for f, n in files.most_common(8)))
    waits = collections.Counter()
    for (d, slug, holder), m in blocked.items():
        if keep(d):
            waits[f'{slug} <- {holder}'] += m
    if waits:
        lines.append('blocked: ' + ', '.join(f'{k} {m:.0f} min' for k, m in waits.most_common(5)))
    costly = sorted((c for c in runs if keep(c['day'])), key=lambda c: -c['usd'])[:5]
    if costly:
        lines.append('costliest: ' + ', '.join(f'{c["slug"]} ${c["usd"]:.2f} {c["wait"]:.0f} min'
                                                + (' (open)' if c['open'] else '') for c in costly))
    if not events:
        lines.append('claims.log: none yet (BLOCKED/SHARED/GATE lines start with claim-conflict-metrics)')
    return '\n'.join(lines).rstrip()


def row(label, r):
    n = lambda k: f'{r[k]:.0f}' if r[k] else '-'
    usd = f'{r["usd"]:.2f}' if r['usd'] else '-'
    return (f'{label:10}  {n("blocked"):>7} {n("shared"):>6} {n("gmerge"):>6} {n("gconfl"):>6} {n("refused"):>7} '
            f'{n("wait"):>6} {n("sess"):>6} {usd:>7}' + (f'  ({r["open"]} open)' if r['open'] else ''))


def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    with open(os.path.join(d, 'summary.log'), 'w', encoding='utf-8') as f:
        f.write('2026-12-17 10:00:00 w1 DONE 20.0 min, 9 turns, $1.00: slug: a | outcome: done | why: x  (a.jsonl)\n'
                '2026-12-17 10:10:00 w1 FINISH-REFUSED a 5.0 min, 8 turns, $0.50: REFUSED conflict tools/x.py '
                'REFUSED conflict .okf/tasks/index.md a: merge conflict in tools/x.py, .okf/tasks/index.md: aborted.\n'
                '2026-12-17 10:40:00 w1 DONE 25.0 min, 9 turns, $0.80: slug: a | outcome: done | why: y  (b.jsonl)\n'
                '2026-12-17 11:00:00 w1 GATE-PASSED a 15.0 min  (g.log)\n'
                '2026-12-17 11:05:00 w1 FINISH-REFUSED a 2.0 min, 3 turns, $0.20: REFUSED conflict tools/x.py\n'
                '2026-12-17 11:30:00 w1 VERIFIED a 3.0 min, 4 turns, $0.30: merged  (v.jsonl)\n'
                '2026-12-17 12:00:00 w2 FINISH-REFUSED b 1.0 min, 2 turns, $0.10: REFUSED receipt-missing ds1 b\n'
                '2026-12-18 09:00:00 w2 FINISH-REFUSED c 1.0 min, 2 turns, $0.10: c: merge conflict in tools/y.py: '
                'aborted.\n'
                '2026-12-18 09:30:00 w2 DONE 10.0 min, 5 turns, $0.40: slug: c | outcome: done | why: z  (c.jsonl)\n')
    with open(os.path.join(d, 'claims.log'), 'w', encoding='utf-8') as f:
        f.write('2026-12-18 08:00:00 BLOCKED p h tools/gen.py\n2026-12-18 08:05:00 BLOCKED p h tools/gen.py\n'
                '2026-12-18 08:10:00 BLOCKED p h tools/gen.py\n2026-12-18 09:00:00 BLOCKED p h tools/gen.py\n'
                '2026-12-18 08:01:00 SHARED q h tools/x.py\n2026-12-18 08:30:00 GATE-MERGED q main -\n'
                '2026-12-18 08:40:00 GATE-CONFLICT r main tools/x.py,tools/y.py\n')
    refused, merged = read_refusals(os.path.join(d, 'summary.log'))
    sessions = worker_report.read_summary(os.path.join(d, 'summary.log'))
    runs = {c['slug']: c for c in chains(refused, merged, sessions)}
    blocked = blocked_minutes(read_claims(os.path.join(d, 'claims.log')))
    out = report(d, today=datetime.date(2026, 12, 18))
    one = report(d, days=1, today=datetime.date(2026, 12, 18))
    checks = [
        ('conflict refusals only (receipt refusal skipped), files from both forms',
         [(s, f) for _, s, f in refused] == [('a', ['.okf/tasks/index.md', 'tools/x.py']), ('a', ['tools/x.py']),
                                             ('c', ['tools/y.py'])]),
        ('a: two refusals, one run to its merge: 80 min, 45 session min, $1.30',
         runs['a'] == {'day': datetime.date(2026, 12, 17), 'slug': 'a', 'refusals': 2, 'open': False, 'wait': 80.0,
                       'sess': 45.0, 'usd': 1.3}),
        ('c: not merged yet is open, counted so far', runs['c']['open'] and runs['c']['wait'] == 30 and
         abs(runs['c']['usd'] - .4) < 1e-9),
        ('blocked: gaps up to 30 min add up, a lone or last sighting is 5 min',
         blocked == {(datetime.date(2026, 12, 18), 'p', 'h'): 20.0}),
        ('report rows', '2026-12-17' in out and 'total' in out and 'tools/x.py 2' in out and 'p <- h 20 min' in out),
        ('day 2026-12-18 row', any(l.split() == ['2026-12-18', '20', '1', '1', '1', '1', '30', '10', '0.40', '(1',
                                                 'open)'] for l in out.splitlines())),
        ('--days 1 keeps only the last day', '2026-12-17' not in one and 'tools/y.py 1' in one),
    ]
    fails = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(('ok   ' if ok else 'FAIL ') + name)
    if fails:
        print(out)
    sys.exit(f'{len(fails)} selftest failure(s)' if fails else 0)


def main(argv):
    if argv == ['--selftest']:
        return selftest()
    days, logs = None, LOGS
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == '--days' and args and args[0].isdigit():
            days = int(args.pop(0))
        elif a == '--logs' and args:
            logs = args.pop(0)
        else:
            sys.exit(__doc__.rstrip().splitlines()[-1])
    print(report(logs, days))


if __name__ == '__main__':
    main(sys.argv[1:])
