"""Lint D sources for GemRB evaluation-order hazards.

stale-read: a transition's DO sets a variable that the target state's transition triggers read.
  GemRB evaluates the next state's triggers before the queued DO actions run, so the trigger sees
  the old value. Not for a transition of SetGlobals only: it is compiled IE_DLG_IMMEDIATE and they run
  first (dsrc.immediate).
dead-end:   a non-final state where no transition can be taken because every one has a trigger
  (reported only when no unconditional transition exists; exhaustiveness is not checked).

usage: dlint.py <dir with .d files> [-v]
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from plain import dsrc

SET = re.compile(r'SetGlobal\("([^"]+)"')
READ = re.compile(r'Global(?:GT|LT)?\("([^"]+)"')


def lint(path):
    name, states = dsrc.parse_d(open(path, encoding='utf-8').read(), path)
    by_label = {s['label']: s for s in states}
    out = []
    for s in states:
        for t in s['trans']:
            if t['next'] is None or (t['dlg'] and t['dlg'] != name):
                continue
            written = {m for a in t['actions'] for m in SET.findall(a)}
            if not written or dsrc.immediate(t['actions']):     # IE_DLG_IMMEDIATE: SetGlobals run first
                continue
            tgt = by_label[t['next']]
            read = {m for tt in tgt['trans'] for line in tt['trigger'] for m in READ.findall(line)}
            hit = written & read
            if hit:
                out.append(f'{name} {s["label"]} -> {t["next"]}: stale-read of {", ".join(sorted(hit))}')
        if s['trans'] and all(t['trigger'] for t in s['trans']) and all(t['reply'] is None for t in s['trans']) \
                and len(s['trans']) == 1:
            out.append(f'{name} {s["label"]}: dead-end risk (single conditional continue)')
    return out


def main(d, verbose=False):
    total = 0
    for fn in sorted(os.listdir(d)):
        if fn.endswith('.d'):
            issues = lint(os.path.join(d, fn))
            total += len(issues)
            for i in issues if verbose else issues[:3]:
                print(i)
    print(f'{total} issues')
    return total


if __name__ == '__main__':
    main(sys.argv[1], '-v' in sys.argv)
