"""Art 3D UI (task ui3d-panels, 2026-12-12): the DS UI panels and buttons redrawn as rendered stone, paper
and bone, at 3x their DS size, so the UI matches the 3D areas.

Each piece keeps DS's own layout: Blender lights a flat slab whose relief is DS's own art (its outline
bevelled, its shading as height) under an area3d-kit material (rock for stone, grain for paper and bone)
recoloured to the piece's own dark/mid/light colours, from the upper left (art/style.json), straight on.
So nine-slice rims, slot boxes and button states fit as before.

    ui3d.py prepare <game dir> <work dir>      DS art -> <work>/<id>_src.png, <id>_height.png, spec.json
    ui3d.py render <work dir> <out dir>        runs Blender (tools/blender/ui_render.py) -> <out>/<id>.png
    ui3d.py all <game dir> [<work dir>]        both, into art/ui3d/<ds1|ds2>/ (work dir default work/ui3d/<game>)

The UI tools take a render through swap(): only when art/ui3d/<game>/<id>.png exists and is exactly 3x the
DS piece they cut; anything else keeps DS's pixels. A swapped image carries info['prescale'] = 3, which
dialogui.nine_slice and dialogui.frames read (they resample it to their own scale instead of 3x nearest).
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, 'art', 'ui3d')
KIT = os.path.join(ROOT, 'art', 'area3d', 'kit.blend')
BLENDER = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')
P = 3                         # render scale (dialogui.SCALE)
BUTTONS = (5016, 19003)       # legacy stone faces, DS1 and DS2 (live buttons use ui_kit)
# id: (kind, crop) per DS BMP. kind picks the kit material (ui_render.KINDS); crop is how the UI tools cut it:
# ('rows', a, b) = dialogui.panel_art, 'bbox' = dialogui.bmp_art (opaque box), None = storeui._bmp (whole),
# ('box', x0, y0, x1, y1) = a fixed cut (storeui's title bar).
ITEMS = {
    3007: ('stone', ('rows', 0, 58)),     # DS1 dialog / UI-mix / store panel
    12003: ('stone', ('rows', 0, 58)),    # DS2's
    **{bmp: ('stone', None) for bmp in BUTTONS},
    13001: ('stone', None),               # the store window's frame
    15001: ('paper', 'bbox'),             # plain paper frame (DSPAP pieces)
    15000: ('paper', 'bbox'),             # paper with a rule and a button box (DSPAPI)
    17000: ('paper', 'bbox'),             # rolled scroll (DSSCROL)
    13008: ('bone', 'bbox'),              # lashed-bone frame round the loot slots (DSBON pieces, DSBONE)
    # ui3d-raw-pieces: the pieces the tools cut pixel by pixel
    13007: ('stone', None),               # 18x18 inventory slot: store slots (DSSLOT), scroll-bar trough (DSSCRL)
    10001: ('stone', ('box', 0, 10, 188, 28)),   # the store's title bar (storeui.stretch_bar)
    12000: ('stone', None),               # portrait frame (uimixui DSUPFRM; DS1 48x47, DS2 73x73)
    12001: ('paper', 'bbox'),             # DS2's torn note sheet (DSNOTE)
    # ICON chunks (key 'ICON<id>'; ui3d-raw-pieces verifier round): uimixui's slot box, and a framed 16x16 ICON
    # rendered whole (a 2 px ring alone is too thin for relief's bevel) whose outer ring uimixui lays over every
    # framed ICON's own picture
    'ICON11100': ('stone', None),         # the 34x34 slot box behind the plain icons (uimixui SLOT)
    'ICON10100': ('stone', None),         # the frame of the ICONs from 10000 (uimixui FRAMED, RING_ICON)
}
# Panels that also get a stone field: <id>F.jpg, FIELD px (3x) of the same material in the panel's mean centre colour,
# no relief, so nine_slice fills a wide window's centre from one piece instead of repeating the 912 px centre.
# FIELD covers the widest nine-slices: DSPD2560 (2560x300) and uimixui's 1920x1080 + rim.
FIELDS = (3007, 12003)
FIELD = (2600, 1140)


def game_key(res):
    return 'ds1' if 3007 in res.types['BMP '] else 'ds2'


def swap(res, bmp, im):
    """-> the rendered piece for BMP `bmp` (3x `im`, info['prescale'] = P, im's info kept), else `im`."""
    from PIL import Image
    path = os.path.join(ART, game_key(res), f'{bmp}.png')
    if bmp not in ITEMS or not os.path.exists(path):
        return im
    r = Image.open(path).convert('RGBA')
    if r.size != (im.width * P, im.height * P):
        print(f'ui3d: {path} is {r.size}, not 3x {im.size}: DS art kept')
        return im
    if bmp in BUTTONS:
        # Keep the render inside the original one-pixel outline, including its rounded corners.
        # Pad with transparency so the filter sees the straight sides at the image boundary too.
        from PIL import ImageFilter, ImageOps
        inside = ImageOps.expand(im.getchannel('A'), 1).filter(ImageFilter.MinFilter(3))
        inside = inside.crop((1, 1, im.width + 1, im.height + 1))
        r.paste(im.resize(r.size, Image.Resampling.NEAREST),
                mask=ImageOps.invert(inside).resize(r.size, Image.Resampling.NEAREST))
    r.info.update(im.info)
    r.info['prescale'] = P
    field = os.path.join(ART, game_key(res), f'{bmp}F.jpg')
    if bmp in FIELDS and os.path.exists(field):
        r.info['field'] = field
    return r


def resample(im, scale):
    """A swapped (prescaled) image -> its DS size times `scale` (Lanczos); any other image: nearest, as before."""
    from PIL import Image
    p = im.info.get('prescale')
    if not p:
        return im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    w, h = im.width // p, im.height // p
    out = im if scale == p else im.resize((w * scale, h * scale), Image.LANCZOS)
    out.info.update(im.info)
    return out


def chunk_ref(key):
    """ITEMS key -> (GFF chunk kind, id): an int is a BMP, 'ICON<n>' an ICON."""
    return ('ICON', int(key[4:])) if isinstance(key, str) and key.startswith('ICON') else ('BMP ', key)


def ds_piece(res, pal, bmp, crop):
    import dsimg
    kind, n = chunk_ref(bmp)
    im = dsimg.decode_upright(res.get(kind, n), 0, kind).to_image(pal).convert('RGBA')
    if crop == 'bbox':
        return im.crop(im.split()[3].getbbox())
    if crop and crop[0] == 'box':
        return im.crop(crop[1:])
    if crop:
        return im.crop((0, crop[1], im.width, crop[2]))
    return im


def colours(im):
    """-> (dark, mid, light) sRGB: mean colour of the opaque pixels at 5-15, 45-55, 85-95% luminance."""
    import numpy as np
    a = np.asarray(im).reshape(-1, 4)
    a = a[a[:, 3] > 0][:, :3].astype(float)
    a = a[np.argsort(a @ [0.299, 0.587, 0.114])]
    n = len(a)
    return [[round(v) for v in a[int(n * lo):max(int(n * hi), int(n * lo) + 1)].mean(0)]
            for lo, hi in ((0.05, 0.15), (0.45, 0.55), (0.85, 0.95))]


def relief(im):
    """DS piece -> (colour/alpha source, height field) at P x: the outline bevelled, DS's shading as height."""
    import numpy as np
    from PIL import Image, ImageFilter
    big = (im.width * P, im.height * P)
    alpha = im.split()[3].resize(big, Image.BICUBIC)
    rgb = im.convert('RGB').resize(big, Image.BICUBIC)
    src = rgb.copy()
    src.putalpha(alpha.point(lambda v: 255 if v > 127 else 0).filter(ImageFilter.GaussianBlur(0.8)))
    a = np.asarray(alpha.point(lambda v: 255 if v > 127 else 0).filter(ImageFilter.GaussianBlur(2 * P)), float) / 255
    bevel = np.clip((a - 0.5) * 2, 0, 1) ** 0.7
    luma = np.asarray(rgb.convert('L').filter(ImageFilter.GaussianBlur(0.6 * P)), float)
    lo, hi = np.percentile(luma[a > 0.5], (2, 98)) if (a > 0.5).any() else (0, 255)
    luma = np.clip((luma - lo) / max(hi - lo, 1), 0, 1)
    h = bevel * (0.55 + 0.45 * luma)
    return src, Image.fromarray((h * 65535).astype(np.uint16))


def prepare(game_dir, work):
    import dsimg
    from gff import GFF, game_file
    res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))
    os.makedirs(work, exist_ok=True)
    spec = {'game': game_key(res), 'scale': P, 'items': []}
    for bmp, (kind, crop) in ITEMS.items():
        kind_, n = chunk_ref(bmp)
        if n not in res.types.get(kind_, {}):
            continue
        im = ds_piece(res, pal, bmp, crop)
        src, height = relief(im)
        src.save(os.path.join(work, f'{bmp}_src.png'))
        height.save(os.path.join(work, f'{bmp}_height.png'))
        spec['items'].append({'id': bmp, 'kind': kind, 'w': src.width, 'h': src.height, 'colours': colours(im)})
        if bmp in FIELDS:                 # the field: DS's mean centre colour, flat, no relief
            from PIL import Image
            c = im.crop((8, 8, im.width - 8, im.height - 8)).convert('RGB').resize((1, 1), Image.BOX).getpixel((0, 0))
            Image.new('RGBA', FIELD, c + (255,)).save(os.path.join(work, f'{bmp}F_src.png'))
            Image.new('I;16', FIELD, 65535).save(os.path.join(work, f'{bmp}F_height.png'))
            spec['items'].append({'id': f'{bmp}F', 'kind': kind, 'w': FIELD[0], 'h': FIELD[1], 'colours': colours(im),
                                  'format': 'JPEG'})
    with open(os.path.join(work, 'spec.json'), 'w', encoding='utf-8') as f:
        json.dump(spec, f, indent=1)
    return spec


def render(work, out):
    os.makedirs(out, exist_ok=True)
    cmd = [BLENDER, '--background', '--factory-startup', '--python',
           os.path.join(ROOT, 'tools', 'blender', 'ui_render.py'), '--', KIT, os.path.abspath(work), os.path.abspath(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if l.startswith('ui3d') or 'Error' in l]
    print('\n'.join(lines) or r.stdout[-2000:], r.stderr[-2000:] if r.returncode else '')
    if r.returncode:
        sys.exit(f'blender failed ({r.returncode})')


SHEET = ('dsp1024.png', 'dsus0.png', 'storewin.png', 'dsoptwin.png', 'dspapi.png', 'dsbone.png', 'dsscrol.png',
         'dsupfrm.png', 'dsnote.png')        # a name missing from `before` (dsnote: DS2 only) is skipped


def sheet(before, after, out, names=SHEET, width=1024):
    """Before/after contact sheet of the UI tools' outputs (two out dirs): each piece DS left, 3D right."""
    from PIL import Image, ImageDraw
    rows = []
    for n in names:
        if not os.path.exists(os.path.join(before, n)):
            continue
        pair = [Image.open(os.path.join(d, n)).convert('RGBA') for d in (before, after)]
        k = min(1.0, (width // 2 - 8) / pair[0].width)
        pair = [im.resize((max(1, int(im.width * k)), max(1, int(im.height * k)))) for im in pair]
        rows.append((n, pair))
    h = sum(p[0].height + 24 for _, p in rows)
    img = Image.new('RGBA', (width, h), (24, 22, 20, 255))
    d, y = ImageDraw.Draw(img), 0
    for n, (b, a) in rows:
        d.text((4, y + 4), f'{n}   DS (left)  /  3D render (right)', fill=(230, 220, 200, 255))
        img.alpha_composite(b, (0, y + 20)); img.alpha_composite(a, (width // 2, y + 20))
        y += b.height + 24
    img.save(out)


if __name__ == '__main__':
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == 'sheet':
        sheet(*a)
    elif cmd == 'prepare':
        prepare(*a)
    elif cmd == 'render':
        render(*a)
    elif cmd == 'all':
        from gff import GFF, game_file
        game = game_key(GFF(game_file(a[0], 'RESOURCE.GFF')))
        work = a[1] if len(a) > 1 else os.path.join(ROOT, 'work', 'ui3d', game)
        prepare(a[0], work)
        render(work, os.path.join(ART, game))
    else:
        sys.exit(__doc__)
