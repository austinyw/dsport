"""Contact sheets of DS1 object sprites, to check their orientation (sprite-orientation-audit).

  sprite_sheet.py stats                 codec / SCMD / frame-count table of every OJFF object
  sprite_sheet.py sheet OUT.png IDS...  one cell per OJFF id (frame 0 as dsimg decodes it, no flip), labelled
  sprite_sheet.py pairs OUT.png IDS...  each OJFF as decoded and flipped, side by side, 3x
  sprite_sheet.py upright OUT.png IDS... like sheet, but as the converters draw them (dsimg.decode_object)
  sprite_sheet.py bmps OUT.png IDS...   the same as sheet for raw BMP ids

Cells (except `upright`) are drawn as dsimg.decode gives them (RLE rows bottom-up), on a grey ground, 2x.
The finding: SEGOBJEX object BMPs are stored top-down, so every object reads upright only in `upright`.
"""
import os, struct, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import dsimg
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


def sheet(g, out, items, cols=12, scale=2, pairs=False, decode=dsimg.decode):
    from PIL import Image, ImageDraw
    cells = []
    for label, chunk in items:
        try:
            im = decode(chunk, 0).to_image(g.default_pal).convert('RGBA')
        except Exception:
            continue
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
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
    canvas.save(out)


def main(argv):
    g = Game(DS1_DATA)
    if argv[0] == 'stats':
        c = Counter((kind, sc if sc in (0, 2) else 'other', 'n>=15' if n >= 15 else 'n<15')
                    for _o, _b, sc, kind, n in objects(g))
        for k, v in sorted(c.items(), key=str):
            print(k, v)
    elif argv[0] == 'sheet':
        want = {int(a) for a in argv[2:]}
        items = [(f'{o}/{b}', g.objex.get('BMP ', b)) for o, b, *_ in objects(g) if o in want]
        sheet(g, argv[1], items)
    elif argv[0] == 'pairs':
        want = {int(a) for a in argv[2:]}
        items = [(f'{o}/{b}', g.objex.get('BMP ', b)) for o, b, *_ in objects(g) if o in want]
        sheet(g, argv[1], items, cols=6, scale=3, pairs=True)
    elif argv[0] == 'upright':
        want = {int(a) for a in argv[2:]}
        items = [(f'{o}/{b}', g.objex.get('BMP ', b)) for o, b, *_ in objects(g) if o in want]
        sheet(g, argv[1], items, decode=dsimg.decode_object)
    elif argv[0] == 'bmps':
        sheet(g, argv[1], [(b, g.objex.get('BMP ', b)) for b in map(int, argv[2:])])


if __name__ == '__main__':
    main(sys.argv[1:])
