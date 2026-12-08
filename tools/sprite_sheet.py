"""Contact sheets of DS1 object sprites, to check their orientation (sprite-orientation-audit).

  sprite_sheet.py stats                 codec / SCMD / frame-count table of every OJFF object
  sprite_sheet.py sheet OUT.png IDS...  one cell per OJFF id (frame 0 as dsimg decodes it, no flip), labelled
  sprite_sheet.py pairs OUT.png IDS...  each OJFF as decoded and flipped, side by side, 3x
  sprite_sheet.py upright OUT.png IDS... like sheet, but as the converters draw them (dsimg.decode_object)
  sprite_sheet.py bmps OUT.png IDS...   the same as sheet for raw BMP ids

Optional flags (before or after subcommand): --scale N (cell pixel scale), --cols N,
--crop x,y,w,h (crop final sheet), --max-dim N (fit final sheet within N px).

Cells (except `upright`) are drawn as dsimg.decode gives them (RLE rows bottom-up), on a grey ground, 2x.
The finding: object RLE frames are stored top-down, so they read upright only in `upright`; PLNR/PLAN frames
(DS2, DSO) already read upright as decoded (dsimg.upright, image-orientation-by-encoding).
"""
import argparse, os, struct, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import dsimg, imgcrop
from paths import DS1_DATA
from region import Game


def objects(g):
    for oid in sorted(g.objex.types['OJFF']):
        oj = g.objex.get('OJFF', oid)
        bmp, sc = struct.unpack_from('<HH', oj, 12)
        if bmp not in g.objex.types.get('BMP ', {}):
            continue
        chunk = g.objex.get('BMP ', bmp)
        try:
            kind = dsimg.decode(chunk, 0).kind
        except Exception:
            kind = 'ERR'
        yield oid, bmp, sc, kind, dsimg.frame_count(chunk)


def sheet(g, out, items, cols=12, scale=2, pairs=False, decode=dsimg.decode, crop=None, max_dim=None):
    from PIL import Image, ImageDraw
    cells = []
    for label, chunk in items:
        try:
            im = decode(chunk, 0).to_image(g.default_pal).convert('RGBA')
        except Exception:
            continue
        if scale != 1:
            im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.NEAREST)
        if pairs:                                   # as decoded | flipped vertically
            two = Image.new('RGBA', (im.width * 2 + 6, im.height), (0, 0, 0, 0))
            two.alpha_composite(im, (0, 0))
            two.alpha_composite(im.transpose(Image.FLIP_TOP_BOTTOM), (im.width + 6, 0))
            im = two
        cells.append((label, im))
    if not cells:
        return
    cw = max(c.width for _, c in cells) + 8
    ch = max(c.height for _, c in cells) + 20
    rows = (len(cells) + cols - 1) // cols
    canvas = Image.new('RGBA', (cw * cols, ch * rows), (110, 110, 110, 255))
    d = ImageDraw.Draw(canvas)
    for i, (label, im) in enumerate(cells):
        x, y = (i % cols) * cw, (i // cols) * ch
        canvas.alpha_composite(im, (x + 4, y + 16))
        d.text((x + 4, y + 2), str(label), fill=(255, 255, 0, 255))
    if crop is not None or max_dim is not None:
        canvas = imgcrop.transform(canvas, crop=crop, max_dim=max_dim)
    canvas.save(out)


def main(argv):
    ap = argparse.ArgumentParser(description='Contact sheets of DS1 object sprites.')
    ap.add_argument('cmd', choices=['stats', 'sheet', 'pairs', 'upright', 'bmps'])
    ap.add_argument('rest', nargs='*')
    ap.add_argument('--scale', type=float, default=None, help='Cell scale factor (default 2, or 3 for pairs)')
    ap.add_argument('--cols', type=int, default=None, help='Columns per row (default 12, or 6 for pairs)')
    ap.add_argument('--crop', type=imgcrop.parse_crop, default=None, help='Crop final sheet x,y,w,h')
    ap.add_argument('--max-dim', type=int, default=None, help='Downscale final sheet so longest side <= N px')
    a = ap.parse_args(argv)
    g = Game(DS1_DATA)
    if a.cmd == 'stats':
        c = Counter((kind, sc if sc in (0, 2) else 'other', 'n>=15' if n >= 15 else 'n<15')
                    for _o, _b, sc, kind, n in objects(g))
        for k, v in sorted(c.items(), key=str):
            print(k, v)
        return
    if len(a.rest) < 2:
        ap.error(f'{a.cmd} needs OUT.png IDS...')
    out, ids = a.rest[0], a.rest[1:]
    kw = dict(crop=a.crop, max_dim=a.max_dim)
    if a.scale is not None:
        kw['scale'] = a.scale
    if a.cols is not None:
        kw['cols'] = a.cols
    if a.cmd == 'sheet':
        want = {int(x) for x in ids}
        items = [(f'{o}/{b}', g.objex.get('BMP ', b)) for o, b, *_ in objects(g) if o in want]
        sheet(g, out, items, **kw)
    elif a.cmd == 'pairs':
        want = {int(x) for x in ids}
        items = [(f'{o}/{b}', g.objex.get('BMP ', b)) for o, b, *_ in objects(g) if o in want]
        kw.setdefault('cols', 6)
        kw.setdefault('scale', 3)
        sheet(g, out, items, pairs=True, **kw)
    elif a.cmd == 'upright':
        want = {int(x) for x in ids}
        items = [(f'{o}/{b}', g.objex.get('BMP ', b)) for o, b, *_ in objects(g) if o in want]
        sheet(g, out, items, decode=dsimg.decode_object, **kw)
    elif a.cmd == 'bmps':
        sheet(g, out, [(b, g.objex.get('BMP ', b)) for b in map(int, ids)], **kw)


if __name__ == '__main__':
    main(sys.argv[1:])
