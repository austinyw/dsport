"""Bulk-dump a Dark Sun install's images and sounds for browsing.

images: every frame of every bitmap-type chunk -> PNG (multi-frame chunks as <id>_<frame>.png)
sounds: BVOC chunks and loose *.VOC -> WAV
Palette: UI chunks (RESOURCE.GFF) use RESOURCE PAL 1000; world sprites/portraits use GPLDATA PAL 1
(DS1 desert) or DS2 RGN001's inline PAL. Placeholder choice; true per-context palettes come later.
Usage: dump_assets.py <game dir> <out dir>
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
import dsimg, voc

IMG_TAGS = {'BMP ', 'CBMP', 'PORT', 'ICON', 'WALL', 'TILE'}


def main(root, out):
    ds2 = os.path.exists(game_file(root, 'OBJEX.GFF'))
    res = GFF(game_file(root, 'RESOURCE.GFF'))
    ui_pal = dsimg.palette(res.get('PAL ', 1000))
    if ds2:
        world_pal = dsimg.palette(GFF(game_file(root, 'RGN001.GFF')).get('PAL ', 1))
    else:
        world_pal = dsimg.palette(GFF(game_file(root, 'GPLDATA.GFF')).get('PAL ', 1))
    stats = {}
    for fname in ['RESOURCE.GFF', 'GPLDATA.GFF', 'OBJEX.GFF' if ds2 else 'SEGOBJEX.GFF']:
        g = GFF(game_file(root, fname))
        pal = ui_pal if fname == 'RESOURCE.GFF' else world_pal
        for tag in sorted(set(g.types) & IMG_TAGS):
            d = os.path.join(out, 'img', fname.split('.')[0].lower(), tag.strip().lower())
            os.makedirs(d, exist_ok=True)
            ok = bad = 0
            for i in sorted(g.types[tag]):
                try:
                    frames = dsimg.decode_all_upright(g.get(tag, i), tag)
                except Exception:
                    bad += 1; continue
                for k, f in enumerate(frames):
                    if isinstance(f, Exception) or f.w == 0 or f.h == 0:
                        bad += 1; continue
                    suffix = f'_{k}' if len(frames) > 1 else ''
                    f.to_image(pal).save(os.path.join(d, f'{i:05d}{suffix}.png'))
                    ok += 1
            stats[f'{fname}:{tag}'] = (ok, bad)
    sd = os.path.join(out, 'sound'); os.makedirs(sd, exist_ok=True)
    ok = bad = 0
    for i in sorted(res.types.get('BVOC', {})):
        try:
            open(os.path.join(sd, f'bvoc{i:04d}.wav'), 'wb').write(voc.voc_to_wav(res.get('BVOC', i))); ok += 1
        except Exception:
            bad += 1
    for p in sorted(os.path.join(root, f) for f in os.listdir(root) if f.upper().endswith('.VOC')):   # any case
        try:
            open(os.path.join(sd, os.path.basename(p)[:-4].lower() + '.wav'), 'wb').write(voc.voc_to_wav(open(p, 'rb').read())); ok += 1
        except Exception:
            bad += 1
    stats['sound'] = (ok, bad)
    for k, (o, b) in stats.items():
        print(f'{k:24} ok={o:5d} failed={b}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
