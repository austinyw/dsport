"""Dark Sun portraits (DS1 and DS2 sets) -> GemRB portrait images + PICTURES.2DA.

Both games keep portraits only as GPLDATA.GFF `PORT` chunks (OpenDS asset-bindings §3); the chunk id is
the portrait id the dialog opcodes pass. DS1: 112 chunks, 32x32 RLE, rows stored bottom-up (decoded
upside-down, so flipped here). DS2: 178 chunks, 72x72 PLNR. Palettes: DS1 GPLDATA PAL 1, DS2 RGN001 PAL 1
(the same choice as dump_assets.py).

Output per portrait, nearest-neighbour upscaled per the art decision (3x):
  D1Pnnn{L,M,S}.bmp / D2Pnnn{L,M,S}.bmp   L = 3x, M = 2x, S = original size; nnn = PORT chunk id
  pictures.2da                          one row per portrait base name (native GemRB chargen table,
                                        bg2 GUICG12 reads it and appends L/M/S)
GENDER is not known yet (1 for every row); HAIR/SKIN/MAJOR/MINOR default to 0.
Usage: portraits.py <out override dir> [DS1 dir] [DS2 dir]; a missing install is skipped with a note.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF
import dsimg

SIZES = (('L', 3), ('M', 2), ('S', 1))


def _first_frame(chunk):
    f = dsimg.decode(chunk, 0)
    if f.w == 0 or f.h == 0:
        raise ValueError('empty frame')
    return f


def extract(game_dir, prefix, out):
    """Write <prefix>nnn{L,M,S}.bmp for every PORT chunk; return the base names written."""
    from PIL import Image, ImageOps
    gpl = GFF(os.path.join(game_dir, 'GPLDATA.GFF'))
    ds2 = os.path.exists(os.path.join(game_dir, 'OBJEX.GFF'))
    pal_src = GFF(os.path.join(game_dir, 'RGN001.GFF')) if ds2 else gpl
    pal = dsimg.palette(pal_src.get('PAL ', 1))
    names = []
    for i in sorted(gpl.types.get('PORT', {})):
        try:
            f = _first_frame(gpl.get('PORT', i))
        except Exception as e:
            print(f'  {prefix} PORT {i}: skipped ({e})')
            continue
        im = f.to_image(pal, transparent=None).convert('RGB')
        if not ds2:
            im = ImageOps.flip(im)
        base = f'{prefix}{i:03d}'
        for suffix, k in SIZES:
            im.resize((im.width * k, im.height * k), Image.NEAREST).save(os.path.join(out, base + suffix + '.bmp'))
        names.append(base)
    return names


def pictures_2da(names):
    rows = ['2DA V1.0', '-1', ' ' * 14 + 'GENDER     HAIR     SKIN     MAJOR    MINOR']
    rows += [n.ljust(14) + '1          0        0        0        0' for n in names]
    return '\n'.join(rows) + '\n'


def main(out, ds1_dir, ds2_dir):
    names = []
    for d, prefix in ((ds1_dir, 'D1P'), (ds2_dir, 'D2P')):
        if d and os.path.exists(os.path.join(d, 'GPLDATA.GFF')):
            n = extract(d, prefix, out)
            print(f'portraits: {prefix} {len(n)} from {d}')
            names += n
        else:
            print(f'portraits: {prefix} skipped, no GPLDATA.GFF in {d}')
    open(os.path.join(out, 'pictures.2da'), 'w').write(pictures_2da(names))
    return names


if __name__ == '__main__':
    a = sys.argv[1:] + [None, None]
    main(a[0], a[1], a[2])
