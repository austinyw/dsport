"""Dev helper: translate one or more regions' talk dialogs into build/tmp_src (D sources) and print stats."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.setrecursionlimit(20000)
from region import Game
import rgn2area
from translate import driver

g = Game(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'Dark Sun'))
regs = [int(x, 16) for x in sys.argv[1:]] or sorted(r for r in g.region_files() if r != 0xFF)
areas = {}
import io, contextlib
for r in sorted(g.region_files()):
    if r == 0xFF:
        continue
    with contextlib.redirect_stdout(io.StringIO()):
        n, e, a = rgn2area.convert(g, r, 'build/tmp_tr', write_are=False)
    areas[r] = a
ctx = driver.Ctx(g.gpldata, areas, 3)
assign, stats, reasons = driver.translate_regions(ctx, regs, 'build/tmp_src')
ctx.tra.write('build/tmp_src/text/strings.tra')
from translate import bafbuild
scripts = bafbuild.translate_inits(ctx, regs, 'build/tmp_src')     # no actors here: talk triggers show as TODO
print(dict(stats), f'| {len(scripts)} area scripts -> build/tmp_src/baf')
for k, v in reasons.most_common(25):
    print(f'{v:6d}  {k}')
