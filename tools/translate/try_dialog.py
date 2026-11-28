"""Dev helper: build single talk-handler dialogs (by name, e.g. G0040001 or 04:0001 with region) and
print where their states come from. Usage: try_dialog.py REGION NAME [NAME...]   (REGION in hex)"""
import sys, os, io, time, collections, contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.setrecursionlimit(20000)
from region import Game
import rgn2area
from translate import driver, dlgbuild

import paths
g = Game(paths.DS1_DATA)
region = int(sys.argv[1], 16)
areas = {}
for r in sorted(g.region_files()):
    if r == 0xFF:
        continue
    with contextlib.redirect_stdout(io.StringIO()):
        n, e, a = rgn2area.convert(g, r, 'build/tmp_tr', write_are=False)
    areas[r] = a
ctx = driver.Ctx(g.gpldata, areas, 3)
ctx.region = region
for name in sys.argv[2:]:
    ch, off = int(name[1:4]), int(name[4:8], 16)
    b = dlgbuild.DialogBuilder(ctx, name, int(os.environ.get('WIDEN', dlgbuild.WIDEN)), bool(os.environ.get('COLLAPSE')))
    t = time.time(); res = 'ok'
    try:
        b.build(ch, off, ())
    except dlgbuild.TooBig:
        res = 'TOO BIG'
    except RecursionError:
        res = 'RECURSION'
    print(f'{name}: {res} states={len(b.states)} runs={b.runs} depth={b.depth} {time.time() - t:.1f}s')
    locs = collections.Counter((k[0] if isinstance(k[0], str) else k[0][0], k[1], k[2], len(k[3]))
                               for k in b.memo)
    for (kind, c, a, sd), v in locs.most_common(2):
        print(f'   {v:5d} states at {kind} chunk {c} {a:#06x} stackdepth {sd}')
    if os.environ.get('NOTES'):
        for c, a, txt, why in dict.fromkeys(b.todo):
            print(f'   note {c}:{a:#06x} {txt}: {why}')
        for i, s in enumerate(b.states[:3]):
            print(f'   s{i}: {s["text"][:100]!r}')
    stacks = collections.Counter(k[3] for k in b.memo)
    print('   distinct stacks:', len(stacks), ' top:', [(tuple((c, hex(x)) for c, x in s[-2:]), v)
                                                     for s, v in stacks.most_common(4)])
    if os.environ.get('RUNS'):
        cnt = collections.Counter()
        orig = dlgbuild.DialogBuilder.run
        def run(self, chunk, addr, stack, env, actions, _o=orig):
            cnt[(chunk, addr, len(stack))] += 1
            return _o(self, chunk, addr, stack, env, actions)
        dlgbuild.DialogBuilder.run = run
        b = dlgbuild.DialogBuilder(ctx, name, int(os.environ.get('WIDEN', dlgbuild.WIDEN)), bool(os.environ.get('COLLAPSE')))
        try:
            b.build(ch, off, ())
        except (dlgbuild.TooBig, RecursionError):
            pass
        dlgbuild.DialogBuilder.run = orig
        for (c, a, sd), v in cnt.most_common(3):
            print(f'   {v:6d} runs from chunk {c} {a:#06x} stackdepth {sd}')
    if os.environ.get('SPREAD'):
        locs2 = collections.Counter((k[1], k[2]) for k in b.memo)
        print('   distinct locations:', len(locs2), ' distinct (loc,stack):', len(set((k[1], k[2], k[3]) for k in b.memo)))
        top = collections.Counter(k[3] for k in b.memo).most_common(6)
        for s, v in top:
            print(f'   {v:5d} states under stack', [(c, hex(x)) for c, x in s])
