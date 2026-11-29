"""Dark Sun cinematic pictures (CMAT/CPAL) -> GemRB PNGs for TextScreen (task cinematic-requests).

DS1 REQUEST(6, who, n) displays full-screen 320x200 pictures from RESOURCE.GFF (CMAT n with palette CPAL n)
for ~1000 retraces (~14 s):
  200: ruined temple (GPL 177, D1RG0B) — 320x200 RLE
  300: Kraxis (GPL 62)                 — 318x198 RLE

DS1 RLE frames are stored bottom-up (decoded upside-down by dsimg._rle, like PORT in portraits.py), so they
are flipped vertically. GemRB reads PNG for MOS backgrounds; we write 3x (DSCIN<n>.png, 960x600) for 720p+
screens and 2x (DSC<n>S.png, 640x400) for smaller screens (800x600).

Called by build_game.extract (Stage A); standalone: cinematics.py <DS1 dir> <out override dir>
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF
import dsimg

SCALES = (('DSCIN{}', 3), ('DSC{}S', 2))


def main(game_dir, out):
    """Extract all CMAT/CPAL pairs from RESOURCE.GFF into out; return list of ids written."""
    from PIL import Image, ImageOps
    res_path = os.path.join(game_dir, 'RESOURCE.GFF')
    if not game_dir or not os.path.exists(res_path):
        print(f'cinematics: skipped, no RESOURCE.GFF in {game_dir}')
        return []
    res = GFF(res_path)
    cmat_ids = sorted(set(res.types.get('CMAT', {})) & set(res.types.get('CPAL', {})))
    os.makedirs(out, exist_ok=True)
    written = []
    for cid in cmat_ids:
        pal = dsimg.palette(res.get('CPAL', cid))
        im = ImageOps.flip(dsimg.decode(res.get('CMAT', cid), 0).to_image(pal, transparent=None).convert('RGB'))
        for fmt, k in SCALES:
            name = fmt.format(cid)
            im.resize((im.width * k, im.height * k), Image.NEAREST).save(os.path.join(out, name + '.png'))
        written.append(cid)
    print(f'cinematics: {len(written)} CMAT/CPAL pictures ({written}) from {game_dir}')
    return written


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
