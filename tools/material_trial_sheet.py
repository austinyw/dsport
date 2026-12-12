"""tools/blender/material_trial.py's renders -> one review sheet: a row per variant, the lit poses (stand SW,
stand E, attack SW) then the same frames as the game would draw them (sprite3d.clown: each role's 12 shades by
lit luminance; the ramps are the 'flat' variant's for every row, so a row differs only in its shading pattern,
as the CRE's colour stats replace the hue in game anyway), and below a row of the ground and wall swatches.

usage: material_trial_sheet.py <render dir> <out png> [--scale 2]
"""
import json, os, sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprite3d                                               # noqa: E402


def main():
    src, out = sys.argv[1], sys.argv[2]
    scale = int(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 2
    meta = json.load(open(os.path.join(src, 'material_trial.json'), encoding='utf-8'))
    variants = [v for v in meta['items'] if 'variant' in v]
    swatches = [v for v in meta['items'] if 'swatch' in v]
    poses = [f'{s}_d{d}' for s, _, d in meta['poses']]
    load = lambda f: np.asarray(Image.open(os.path.join(src, f)).convert('RGBA'))
    lit = {(v['variant'], p): load(f"fig_{v['variant']}_{p}.png") for v in variants for p in poses}
    ids = {k: load(f'fig_{k[0]}_{k[1]}_id.png') for k in lit}
    info = {'roles': meta['roles'], 'role_rgb': meta['role_rgb']}
    game, flat_pal = {}, None
    for v in [v['variant'] for v in variants]:                # 'flat' first: its ramps colour every row
        keys = [k for k in lit if k[0] == v]
        pal, idx = sprite3d.clown(info, {k: lit[k] for k in keys}, {k: ids[k] for k in keys})
        flat_pal = flat_pal or pal
        lut = np.array(flat_pal, np.uint8)
        for k in keys:
            a = np.zeros(lit[k].shape, np.uint8)
            a[..., :3] = lut[idx[k]]
            a[..., 3] = np.where(idx[k] > 0, 255, 0)
            game[k] = a
    union = None
    for a in lit.values():
        b = Image.fromarray(a).getbbox()
        union = b if union is None else (min(union[0], b[0]), min(union[1], b[1]), max(union[2], b[2]), max(union[3], b[3]))
    x0, y0, x1, y1 = union[0] - 2, union[1] - 2, union[2] + 2, union[3] + 2
    cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
    label_w, head = 150, 20
    cols = 2 * len(poses)
    sw = [Image.open(os.path.join(src, f"swatch_{s['swatch']}.png")).convert('RGBA') for s in swatches]
    sw = [im.crop(im.getbbox()) for im in sw]
    sw = [im.resize((im.width * scale, im.height * scale), Image.NEAREST) for im in sw]
    sw_h = max(im.height for im in sw) + head
    W = max(label_w + cols * cw + 10, sum(max(im.width, 150) + 10 for im in sw) + 10)
    H = head + len(variants) * ch + sw_h + 10
    sheet = Image.new('RGBA', (W, H), (96, 90, 82, 255))
    d = ImageDraw.Draw(sheet)
    for j, p in enumerate(poses):
        d.text((label_w + j * cw + 4, 4), f'lit {p}', fill=(255, 255, 255))
        d.text((label_w + (len(poses) + j) * cw + 4, 4), f'game {p}', fill=(255, 255, 210))
    for i, v in enumerate(variants):
        y = head + i * ch
        d.text((4, y + ch // 2 - 12), v['variant'], fill=(255, 255, 255))
        d.text((4, y + ch // 2), f"L {v['leather'] or 'flat'}", fill=(220, 220, 220))
        d.text((4, y + ch // 2 + 12), f"W {v['wood'] or 'flat'}", fill=(220, 220, 220))
        for j, p in enumerate(poses):
            for g, src_imgs in enumerate((lit, game)):
                im = Image.fromarray(src_imgs[(v['variant'], p)]).crop((x0, y0, x1, y1))
                im = im.resize((cw, ch), Image.NEAREST)
                sheet.alpha_composite(im, (label_w + (g * len(poses) + j) * cw, y))
    y, x = head + len(variants) * ch + 4, 10
    for s, im in zip(swatches, sw):
        d.text((x, y), f"{s['swatch']}: {s['material']}", fill=(255, 255, 255))
        sheet.alpha_composite(im, (x, y + head))
        x += max(im.width, 150) + 10
    sheet.convert('RGB').save(out)
    print('SHEET', out, sheet.size)


if __name__ == '__main__':
    main()
