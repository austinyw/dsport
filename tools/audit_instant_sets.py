"""Audit built BAFs for Continue() blocks whose instant actions change what a block below them tests.

GemRB runs an instant.ids action at once when the actor's queue is empty (`Scriptable::AddAction`), so the
leading instant actions of a matched Continue() block (those before its first queued action) can change a
variable, timer or allegiance before the blocks below it are tested in the same pass. bafbuild holds such
blocks with a leading `NoAction()` (`queue_holds`) in side/prefix blocks; this scans every built script
(task instant-sets-unheld-blocks-audit). The queue is empty at a pass's first matching block (GemRB Stop()s it),
so this is an upper bound: a block after one that queued a non-instant action queues its instants too.
A hit is a (block, block below) pair; pairs whose top-level Global() literals exclude each other are skipped,
and "same-section" means both sit under the same `//` header (one translated unit).

usage: audit_instant_sets.py BAFDIR [BAFDIR ...] [--all]   (prints one line per hit; --all lists every hit,
       default a summary per kind plus the first hits)
"""
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def instant_names():
    names = set()
    for line in (ROOT / 'gemrb/override/instant.ids').read_text().splitlines():
        m = re.match(r'\s*\d+\s+(\w+)\(', line)
        if m:
            names.add(m.group(1).lower())
    return names


_ACT = re.compile(r'\s*(\w+)\(')
_VAR = re.compile(r'"([^"]+)","([^"]+)"')
_TIMER = re.compile(r'StartTimer\((\d+)')
_OBJ = re.compile(r'Change(?:EnemyAlly|Specifics)\(("[^"]+"|\w+(?:\([^)]*\))?)')


def blocks(text):
    """(cond lines, action lines, section) per IF block, in order; section = the last `//` header line above."""
    out = []
    heads = [(m.start(), m.group(0)) for m in re.finditer(r'^//.*$', text, re.M)]
    for m in re.finditer(r'^IF\s*\n(.*?)^THEN\s*\n(.*?)^END', text, re.S | re.M):
        conds = [l.strip() for l in m.group(1).splitlines() if l.strip()]
        acts = [l.split('//')[0].strip() for l in m.group(2).splitlines()
                if l.strip() and not l.strip().startswith('RESPONSE')]
        sec = max((h for h in heads if h[0] < m.start()), default=(0, ''))
        out.append((conds, acts, sec))
    return out


_EQ = re.compile(r'^(!?)Global\("([^"]+)","([^"]+)",(-?\d+)\)$')


def fixed(conds):
    """{(NAME, AREA): (value, negated)} for the top-level Global() literals of a block (not inside an OR)."""
    out, ors = {}, 0
    for c in conds:
        if ors:
            ors -= 1
            continue
        m = re.match(r'OR\((\d+)\)', c)
        if m:
            ors = int(m.group(1))
            continue
        m = _EQ.match(c)
        if m:
            out.setdefault((m.group(2).upper(), m.group(3).upper()), []).append((int(m.group(4)), bool(m.group(1))))
    return out


def top(conds):
    """The trigger lines of a block that are not OR() lines or inside an OR."""
    out, ors = [], 0
    for c in conds:
        m = re.match(r'OR\((\d+)\)', c)
        if ors:
            ors -= 1
        elif m:
            ors = int(m.group(1))
        else:
            out.append(c)
    return out


def exclusive(a, b, written):
    """True when the Global() literals of a and b cannot both hold for a variable `written` does not touch."""
    for k, la in a.items():
        if ('var',) + k in written or k not in b:
            continue
        for va, na in la:
            for vb, nb in b[k]:
                if (not na and not nb and va != vb) or (na != nb and va == vb):
                    return True
    return False


def writes(acts, inst):
    """Keys the leading instant actions write: ('var', NAME, AREA), ('timer', id), ('obj', name), ('time',)."""
    out = []
    for a in acts:
        m = _ACT.match(a)
        if not m or m.group(1).lower() not in inst:
            break
        name = m.group(1).lower()
        if name.startswith('setglobal'):
            v = _VAR.search(a)
            if v:
                out.append((('var', v.group(1).upper(), v.group(2).upper()), m.group(1)))
        elif name == 'starttimer':
            t = _TIMER.search(a)
            if t:
                out.append((('timer', t.group(1)), m.group(1)))
        elif name in ('changeenemyally', 'changespecifics'):
            o = _OBJ.search(a)
            if o:
                out.append((('obj', o.group(1).strip('"').upper()), m.group(1)))
        elif name == 'daynight':
            out.append((('time',), m.group(1)))
    return out


def reads(conds):
    keys = set()
    for c in conds:
        for v in _VAR.finditer(c):
            keys.add(('var', v.group(1).upper(), v.group(2).upper()))
        t = re.search(r'Timer(?:Expired|Active)\((\d+)', c)
        if t:
            keys.add(('timer', t.group(1)))
        for o in re.finditer(r'"([^"]+)"|\b(Player\d|Myself|LastTrigger\w*)\b', c):
            keys.add(('obj', (o.group(1) or o.group(2)).upper()))
        if re.search(r'\b(TimeOfDay|Time|TimeGT|TimeLT)\(', c):
            keys.add(('time',))
    return keys


def audit(path, inst):
    bl = blocks(path.read_text(errors='replace'))
    rd = [reads(c) for c, _, _ in bl]
    fx = [fixed(c) for c, _, _ in bl]
    hits = []
    for i, (conds, acts, sec) in enumerate(bl):
        if not acts or acts[-1] != 'Continue()':
            continue
        ws = writes(acts, inst)
        wkeys = {k for k, _ in ws}
        for key, act in ws:
            for j in range(i + 1, len(bl)):
                tj = top(bl[j][0])
                negated = any(('!' + c) in tj or (c.startswith('!') and c[1:] in tj)
                              for c in top(conds) if not _VAR.search(c))
                if key in rd[j] and not negated and not exclusive(fx[i], fx[j], wkeys):
                    same = 'same-section' if bl[j][2] == sec else 'other-section'
                    hits.append((path.name, i, j, act, key, conds, same))
    return hits


def kind(conds):
    c = ' '.join(conds)
    if 'BitCheck(' in c and '_ARM' in c:
        return 'armsets'
    if 'DS_AREA' in c:
        return 'init'
    if c.startswith('BitCheck("IX'):
        return 'instances'
    if 'DSC' in c and 'Exists(Player1[' in c:
        return 'coords'
    return 'other'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    inst = instant_names()
    hits = []
    for d in args:
        for p in sorted(Path(d).glob('*.baf')):
            hits += audit(p, inst)
    seen = Counter()
    for f, i, j, act, key, conds, same in hits:
        seen[(f, act, key[0], same)] += 1
    files = Counter(f for f, *_ in hits)
    print(f'{len(hits)} hits in {len(files)} scripts')
    print('  by kind:', dict(Counter((kind(h[5]), h[6]) for h in hits)))
    for (f, act, k, same), n in sorted(seen.items()):
        print(f'  {f}: {act} -> {k} {same} x{n}')
    if '--all' in sys.argv:
        for f, i, j, act, key, conds, same in hits:
            print(f'{f} block {i} -> block {j}: {act} {key} [{kind(conds)} {same}] {" & ".join(conds)[:160]}')


if __name__ == '__main__':
    main()
