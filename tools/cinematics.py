"""Dark Sun cinematic pictures (CMAT/CPAL) -> GemRB PNGs for TextScreen (task cinematic-requests).

DS1 REQUEST(6, who, n) displays full-screen 320x200 pictures from RESOURCE.GFF (CMAT n with palette CPAL n)
for ~1000 retraces (~14 s):
  200: ruined temple (GPL 177, D1RG0B) — 320x200 RLE
  300: Kraxis (GPL 62)                 — 318x198 RLE

DS1 RLE frames are stored bottom-up (decoded upside-down by dsimg._rle, like PORT in portraits.py), so they
are flipped vertically. GemRB reads PNG for MOS backgrounds; we write 3x (DSCIN<n>.png, 960x600) for 720p+
screens and 2x (DSC<n>S.png, 640x400) for smaller screens (800x600).

Called by build_game.extract (Stage A); standalone: cinematics.py <DS1 dir> <out override dir>.
DS1's decree page (CINE.GFF): ds1_decree(), also called by build_game.extract.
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


# DS1's decree (task ds1-decree-scroll): after START GAME the original shows King Tectuktitlay's decree ("By order
# of the Mighty and Omnipotent King Tectuktitlay, all slaves fit to carry a sword shall fight in the arena ...",
# parchment with a red seal; DS1 capture 005) before the arena. It is no GPL text: it is CINE.GFF BMA 9 frame 0, a
# baked 320x200 page (frame 1 is only the torn edges; frame 0's indices equal capture 005's pixel for pixel).
# Colours: CINE PAL 10 up to index 160; 161-192 (the seal) are zero in every PAL of every GFF, so the live VGA
# palette of capture 005 (palette-mode PNG) gives them, as 6-bit values. Played once on a new game by the start
# area's script (build_game.new_game_decree), as a one-row TextScreen sequence (skipped under SkipIntroVideos).
DECREE_BMA, DECREE_PAL, DECREE_HOLD = 9, 10, 15000
DECREE_SEAL = bytes.fromhex(   # palette indices 161-192, 6-bit RGB
    '3f20103f190c3f11083f08033c00003a00003700003500003200003001002d010038281e36241b352219332117321f16311d14301b12'
    '2f1a112d180f2c170e2b150d2a140b28120a281008290f072b0d062c0c052e0a042f08033106022a0401')
DECREE_TABLE, DECREE_BIG, DECREE_SMALL = 'DSDECREE', 'DSDECRB', 'DSDECRS'


def ds1_decree(game_dir, out):
    """Write the decree page (DSDECRB 3x, DSDECRS 2x) and its one-row DSDECREE sequence table into out;
    False when the game has no CINE.GFF."""
    from PIL import Image
    path = game_file(game_dir or '', 'CINE.GFF')
    if not os.path.exists(path):
        print(f'cinematics: decree skipped, no CINE.GFF in {game_dir}')
        return False
    cine = GFF(path)
    raw = bytearray(cine.get('PAL ', DECREE_PAL))
    raw[161 * 3:193 * 3] = DECREE_SEAL
    im = dsimg.decode_upright(cine.get('BMA ', DECREE_BMA), 0, 'BMA ').to_image(dsimg.palette(raw), transparent=None)
    im = im.convert('RGB')
    os.makedirs(out, exist_ok=True)
    for name, k in ((DECREE_BIG, 3), (DECREE_SMALL, 2)):
        im.resize((im.width * k, im.height * k), Image.NEAREST).save(os.path.join(out, name + '.png'))
    w, h = im.size
    open(os.path.join(out, DECREE_TABLE + '.2da'), 'w').write(
        '2DA V1.0\n*\n      BIG       W    H    SMALL     W2   H2   HOLD\n'
        f'0     {DECREE_BIG} {3 * w:<4} {3 * h:<4} {DECREE_SMALL} {2 * w:<4} {2 * h:<4} {DECREE_HOLD}\n')
    print(f'cinematics: DS1 decree (CINE BMA {DECREE_BMA}, {w}x{h}), table {DECREE_TABLE}')
    return True


# DS2 (task ds2-intro-cinematic): no CINE.GFF and no CMAT; its pictures are RESOURCE.GFF BMPs.
#   BMP 11150-11163: the Ravager intro, 320x200 stills with the story caption drawn in, each with PAL <same id>,
#                    shown in id order (the captions read as one story; CSEQ 1000 is only a MIDI);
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
        open(os.path.join(out, table + '.2da'), 'w').write('\n'.join(rows) + '\n')
    print(f'cinematics: DS2 {len(DS2_STILLS)} stills, {len(DS2_CREDITS)} credit cards, {len(DS2_PAGES)} text pages, '
          f'tables {", ".join(t[0] for t in DS2_TABLES)}')
    return sizes


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
    ds1_decree(sys.argv[1], sys.argv[2])
