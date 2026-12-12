"""tools/blender/gear_trial.py's renders -> one review sheet: a row per item, a column group per variant
(placeholder first), each group the poses stand SW, attack SW (shoot for the bow), stand E.

usage: gear_trial_sheet.py <render dir> <out png> [--scale 2]
"""
import json, os, sys

from PIL import Image, ImageDraw


def main():
    src, out = sys.argv[1], sys.argv[2]
    scale = int(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 2
    meta = json.load(open(os.path.join(src, 'gear_trial.json'), encoding='utf-8'))
    items = list(dict.fromkeys(v['item'] for v in meta['variants']))
    names = ['placeholder'] + list(dict.fromkeys(v['variant'] for v in meta['variants']))
    poses = [('attack' if s == 'attack' else s, d) for s, _, d in meta['poses']]
    imgs, boxes = {}, {}
    for f in os.listdir(src):
        if f.endswith('.png'):
            im = Image.open(os.path.join(src, f)).convert('RGBA')
            imgs[f[:-4]] = im
            b, item = im.getbbox(), f.split('_')[0]
            if b:
                a = boxes.get(item, b)
                boxes[item] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
    boxes = {k: (b[0] - 3, b[1] - 3, b[2] + 3, b[3] + 3) for k, b in boxes.items()}   # one crop per row (item)
    cw = max(b[2] - b[0] for b in boxes.values()) * scale
    head, left, gap = 34, 70, 10
    gw = cw * len(poses) + gap
    rows = [(b[3] - b[1]) * scale for b in (boxes[i] for i in items)]
    sheet = Image.new('RGB', (left + gw * len(names), head + sum(rows)), (58, 54, 48))
    dr = ImageDraw.Draw(sheet)
    for c, n in enumerate(names):
        dr.text((left + c * gw + 4, 4), n, fill=(240, 230, 200))
        dr.text((left + c * gw + 4, 18), 'stand SW / attack SW / stand E', fill=(170, 160, 140))
    y = head
    for r, item in enumerate(items):
        box, ch = boxes[item], rows[r]
        dr.text((6, y + ch // 2), item, fill=(240, 230, 200))
        for c, n in enumerate(names):
            for p, (seq, d) in enumerate(poses):
                im = imgs.get(f'{item}_{n}_{seq}_d{d}')
                if im is None:
                    continue
                tile = im.crop(box).resize(((box[2] - box[0]) * scale, ch), Image.NEAREST)
                bg = Image.new('RGBA', (cw, ch), (92, 84, 70, 255))
                bg.alpha_composite(tile, ((cw - tile.width) // 2, 0))
                sheet.paste(bg.convert('RGB'), (left + c * gw + p * cw, y))
        y += ch
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    print('SHEET', out, sheet.size, 'columns', ', '.join(names))


main()
