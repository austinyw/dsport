"""Review sheet for rendered figures on an area background, as the game draws them (sprite3d-grime-pass).

usage: grime_review.py <out png> <area png> <x,y> <label=frames dir> [<label=frames dir> ...] [--zoom N]
                       [--shots seq:dir:frame,...]

Each frames dir is a render_sprites.py output (stand and walk at least). Its frames go through sprite3d.clown,
as `sprite3d.py bam` does (each role shaded by its own lit luminance), and are drawn with the FIRST dir's preview
palette, so every column shows the same colours and only the shading (the wear) differs; the engine later swaps
the palette for the CRE's colours. One row per frames dir: stand d0, d1, d6 and walk d7 frame 3, each standing on
the area crop centred at x,y (area pixels, the game's scale), so the figure is compared at game zoom; --zoom
(default 2) scales the whole sheet with nearest neighbour so single pixels can be judged.
"""
import os, sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprite3d                                                     # noqa: E402

SHOTS = (('stand', 0, 0), ('stand', 1, 0), ('stand', 6, 0), ('walk', 7, 3))
CELL = 110                                                          # area px per figure


def frames(d):
    info, lit = sprite3d.load(d)
    _, ids = sprite3d.load(d, '_id')
    keep = {k: v for k, v in lit.items() if k in SHOTS or k[0] in ('stand', 'walk')}
    pal, idx = sprite3d.clown(info, keep, {k: ids[k] for k in keep})
    return info, pal, idx


def main():
    args = [a for a in sys.argv[1:]]
    zoom = 2
    if '--zoom' in args:
        i = args.index('--zoom')
        zoom = int(args[i + 1])
        del args[i:i + 2]
    if '--shots' in args:                                           # seq:dir:frame,... (default SHOTS)
        i = args.index('--shots')
        global SHOTS
        SHOTS = tuple((s, int(d), int(k)) for s, d, k in (x.split(':') for x in args[i + 1].split(',')))
        del args[i:i + 2]
    out, area, xy, sets = args[0], args[1], args[2], args[3:]
    cx, cy = (int(v) for v in xy.split(','))
    w, h = CELL * len(SHOTS), 150
    bg = Image.open(area).convert('RGBA').crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2))
    sheet = Image.new('RGBA', (60 + w, h * len(sets)), (40, 36, 32, 255))
    draw = ImageDraw.Draw(sheet)
    pal0 = None
    for r, spec in enumerate(sets):
        label, d = spec.split('=', 1)
        info, pal, idx = frames(d)
        pal0 = pal0 or pal
        lut = np.array([(*c, 255) for c in pal0], np.uint8)
        lut[0, 3] = 0                                               # index 0: transparent
        row = bg.copy()
        ax, ay = info['anchor']
        for c, key in enumerate(SHOTS):
            fig = Image.fromarray(lut[idx[key]], 'RGBA')
            # sprite3d squeezes nothing further: the render is already at game scale (render_sprites --ppm)
            row.alpha_composite(fig, (CELL * c + CELL // 2 - ax, h - 25 - ay))
        sheet.alpha_composite(row, (60, r * h))
        draw.text((4, r * h + h // 2), label, fill=(255, 255, 255, 255))
    if zoom > 1:
        sheet = sheet.resize((sheet.width * zoom, sheet.height * zoom), Image.NEAREST)
    sheet.convert('RGB').save(out)
    print('SHEET', out, sheet.size)


if __name__ == '__main__':
    main()
