"""Dark Sun cinematic pictures (CMAT/CPAL) -> GemRB PNGs for TextScreen (task cinematic-requests).

DS1 REQUEST(6, who, n) displays full-screen 320x200 pictures from RESOURCE.GFF (CMAT n with palette CPAL n)
for ~1000 retraces (~14 s):
  200: ruined temple (GPL 177, D1RG0B) — 320x200 RLE
  300: Kraxis (GPL 62)                 — 318x198 RLE

DS1 RLE frames are stored bottom-up (decoded upside-down by dsimg._rle, like PORT in portraits.py), so they
are flipped vertically. GemRB reads PNG for MOS backgrounds; we write 3x (DSCIN<n>.png, 960x600) for 720p+
screens and 2x (DSC<n>S.png, 640x400) for smaller screens (800x600).

Called by build_game.extract (Stage A); standalone: cinematics.py <DS1 dir> <out override dir>.
DS1's CINE.GFF movies (the intro, the new-game decree): tools/acf2mve.py.
DS2 (no CMAT/CPAL): ds2(), called by build_ds2.extract; see the DS2 notes above it.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
import dsimg

SCALES = (('DSCIN{}', 3), ('DSC{}S', 2))


def main(game_dir, out):
    """Extract all CMAT/CPAL pairs from RESOURCE.GFF into out; return list of ids written."""
    from PIL import Image
    res_path = game_file(game_dir, 'RESOURCE.GFF')
    if not game_dir or not os.path.exists(res_path):
        print(f'cinematics: skipped, no RESOURCE.GFF in {game_dir}')
        return []
    res = GFF(res_path)
    cmat_ids = sorted(set(res.types.get('CMAT', {})) & set(res.types.get('CPAL', {})))
    os.makedirs(out, exist_ok=True)
    written = []
    for cid in cmat_ids:
        pal = dsimg.palette(res.get('CPAL', cid))
        im = dsimg.decode_upright(res.get('CMAT', cid), 0, 'CMAT').to_image(pal, transparent=None).convert('RGB')
        for fmt, k in SCALES:
            name = fmt.format(cid)
            im.resize((im.width * k, im.height * k), Image.NEAREST).save(os.path.join(out, name + '.png'))
        written.append(cid)
    print(f'cinematics: {len(written)} CMAT/CPAL pictures ({written}) from {game_dir}')
    return written


# DS2 (task ds2-intro-cinematic): no CINE.GFF and no CMAT; its pictures are RESOURCE.GFF BMPs.
#   BMP 11150-11163: the Ravager intro, 320x200 stills with the story caption drawn in, each with PAL <same id>,
#                    in id order (the captions read as one story; CSEQ 1000 is only a MIDI). Not shown at a new
#                    game: DS2's intro is the voiced 1.FLI at startup (fli2mve, D2FLI1; ds2-new-game-movies-only-
#                    intro); where DSUN.EXE uses these stills is open (ds2-intro-stills-use);
#   BMP 11164:       11157's portal without its caption (not part of the intro, written for later use);
#   BMP 11166-11174: credit cards (PAL 1000: gold letters, as the title screens);
#   BMP 11101-11138: 122x154 text pages, the Lord Warrior's mid-game monologues (not the intro; PAL 1000 assumed).
# Orientation follows the encoding (dsimg.upright): the RLE ones (11157, 11164 and most text pages) are
# flipped, the PLNR/PLAN ones are not (image-orientation-by-encoding, 2026-12-08).
# Names (8-char resrefs): <big prefix><id> at 3x, <small prefix><id> at 2x. A sequence is a 2DA named as the
# TextScreen() argument; TextScreen.py plays its rows in order (BIG W H SMALL W2 H2 HOLD_MS).
DS2_INTRO = list(range(11150, 11164))
DS2_STILLS = DS2_INTRO + [11164]
DS2_CREDITS = list(range(11166, 11175))
DS2_PAGES = list(range(11101, 11139))
DS2_SETS = ((DS2_STILLS, 'D2I', 'D2J', None), (DS2_CREDITS, 'D2C', 'D2D', 1000), (DS2_PAGES, 'D2T', 'D2U', 1000))
DS2_TABLES = (('D2INTRO', DS2_INTRO, 'D2I', 'D2J', 7000), ('D2CREDIT', DS2_CREDITS, 'D2C', 'D2D', 5000))


def ds2(game_dir, out):
    """Write DS2's intro stills, credit cards and text pages (3x and 2x PNGs) and the D2INTRO/D2CREDIT sequence
    tables into out; return {id: (w, h)} of the pictures written (1x sizes)."""
    from PIL import Image
    res_path = game_file(game_dir or '', 'RESOURCE.GFF')
    if not os.path.exists(res_path):
        print(f'cinematics: DS2 skipped, no RESOURCE.GFF in {game_dir}')
        return {}
    res = GFF(res_path)
    os.makedirs(out, exist_ok=True)
    sizes = {}
    for ids, big, small, pal_id in DS2_SETS:
        for i in ids:
            pal = dsimg.palette(res.get('PAL ', pal_id or i))
            im = dsimg.decode_upright(res.get('BMP ', i), 0).to_image(pal, transparent=None).convert('RGB')
            for name, k in ((big + str(i), 3), (small + str(i), 2)):
                im.resize((im.width * k, im.height * k), Image.NEAREST).save(os.path.join(out, name + '.png'))
            sizes[i] = im.size
    for table, ids, big, small, hold in DS2_TABLES:
        rows = ['2DA V1.0', '*', '      BIG       W    H    SMALL     W2   H2   HOLD']
        for n, i in enumerate(ids):
            w, h = sizes[i]
            rows.append(f'{n:<5} {big}{i} {3 * w:<4} {3 * h:<4} {small}{i} {2 * w:<4} {2 * h:<4} {hold}')
        open(os.path.join(out, table + '.2da'), 'w', encoding='ascii', newline='\n').write('\n'.join(rows) + '\n')
    print(f'cinematics: DS2 {len(DS2_STILLS)} stills, {len(DS2_CREDITS)} credit cards, {len(DS2_PAGES)} text pages, '
          f'tables {", ".join(t[0] for t in DS2_TABLES)}')
    return sizes


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
