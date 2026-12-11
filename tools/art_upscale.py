"""Compare upscalers on a sample of DS1 art, side by side (art-upscale-trial).

    python tools/art_upscale.py [--out DIR] [--sdxl]

Takes native-size DS1 images (portraits, slot icons, scenery object sprites, a UI panel, a crop of one area's tiles),
scales each 3x with every method below and writes one sheet per group to DIR (default the main checkout's
build/art-trial/, so the sheets outlive a worktree). Methods need only Pillow and numpy:
  nearest   today's placeholder (pixel blocks)
  bicubic   Pillow bicubic (soft)
  lanczos   Pillow Lanczos (sharper, slight ringing)
  scale3x   AdvMAME3x / Scale3x pixel-art scaler: rounds diagonal edges, keeps flat colour areas crisp
  scale3x+s Scale3x then Pillow SMOOTH: takes the stair-steps off what Scale3x leaves
  xbrz      xBRZ, the stronger pixel-art scaler (xbrz.py in .venv)
--esrgan adds Real-ESRGAN x4plus and x4plus-anime through ComfyUI (4x, then Lanczos to 3x).
--sdxl adds the area crop repainted by SDXL through art/style.json's `area` job (needs the local ComfyUI server).
Transparent sprite pixels are shown on a dark grey ground; for real use the scalers would need alpha handling.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths  # noqa: E402

IMG = os.path.join(paths.MAIN, 'extract', 'ds1', 'img')
AREA = os.path.join(paths.MAIN, 'work', 'ds1', 'merged', 'areas', 'D1RG02.png')   # exact 3x nearest of the area
GROUND = (40, 40, 40)
K = 3

GROUPS = {   # group: (files under IMG, display zoom of the 3x result so small art can be judged)
    'portraits': ([f'gpldata/port/{i:05d}.png' for i in (1, 2, 3, 4, 5, 6)], 2),
    'icons': ([f'resource/bmp/13007_{i}.png' for i in (0, 1, 10, 11, 12, 13)]
              + [f'segobjex/bmp/{n}.png' for n in ('00010', '00200', '00400', '00600')], 2),
    'ui_panel': (['resource/bmp/13003.png', 'resource/bmp/13002.png'], 1),
}


def load_rgb(path):
    im = Image.open(path)
    if im.mode == 'P' and 'transparency' in im.info or im.mode in ('RGBA', 'LA'):
        im = im.convert('RGBA')
        bg = Image.new('RGBA', im.size, GROUND + (255,))
        return Image.alpha_composite(bg, im).convert('RGB')
    return im.convert('RGB')


def area_crop(x=880, y=620, w=336, h=336):
    """A native-size crop of D1RG02 (the merged PNG is an exact 3x nearest-neighbour of it)."""
    a = np.array(Image.open(AREA).convert('RGB'))[::3, ::3]
    return Image.fromarray(a[y:y + h, x:x + w])


def scale3x(im):
    """AdvMAME3x on an RGB image."""
    a = np.array(im, np.uint32)
    p = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    q = np.pad(p, 1, mode='edge')
    A, B, C = q[:-2, :-2], q[:-2, 1:-1], q[:-2, 2:]
    D, E, F = q[1:-1, :-2], q[1:-1, 1:-1], q[1:-1, 2:]
    G, H, I = q[2:, :-2], q[2:, 1:-1], q[2:, 2:]
    on = (B != H) & (D != F)
    pick = lambda cond, v: np.where(on & cond, v, E)
    out = [
        pick(D == B, D),
        pick(((D == B) & (E != C)) | ((B == F) & (E != A)), B),
        pick(B == F, F),
        pick(((D == B) & (E != G)) | ((D == H) & (E != A)), D),
        E,
        pick(((B == F) & (E != I)) | ((H == F) & (E != C)), F),
        pick(D == H, D),
        pick(((D == H) & (E != I)) | ((H == F) & (E != G)), H),
        pick(H == F, F),
    ]
    h, w = p.shape
    r = np.zeros((h * 3, w * 3), np.uint32)
    for i, o in enumerate(out):
        r[i // 3::3, i % 3::3] = o
    rgb = np.stack([(r >> 16) & 255, (r >> 8) & 255, r & 255], -1).astype(np.uint8)
    return Image.fromarray(rgb)


METHODS = {
    'nearest': lambda im: im.resize((im.width * K, im.height * K), Image.NEAREST),
    'bicubic': lambda im: im.resize((im.width * K, im.height * K), Image.BICUBIC),
    'lanczos': lambda im: im.resize((im.width * K, im.height * K), Image.LANCZOS),
    'scale3x': scale3x,
    'scale3x+s': lambda im: scale3x(im).filter(ImageFilter.SMOOTH),
    'xbrz': lambda im: xbrz3(im),
}
# ESRGAN models (ComfyUI's models/upscale_models/, official BSD-3 Real-ESRGAN releases, art-upscale-choice):
# 4x, scaled down to 3x with Lanczos; need the ComfyUI server (--esrgan)
ESRGAN = {'esrgan': 'RealESRGAN_x4plus.pth', 'esrgan-anime': 'RealESRGAN_x4plus_anime_6B.pth'}
_n = [0]


def xbrz3(im):
    """xBRZ 3x (the xbrz.py package in .venv, built from its GitHub source: the PyPI sdist lacks xbrz.h)."""
    import xbrz
    return xbrz.scale_pillow(im.convert('RGBA'), K).convert('RGB')


def esrgan(model, im, out_dir):
    import art_style
    _n[0] += 1
    src, dst = (os.path.join(out_dir, 'tmp', f'{_n[0]:03d}{s}.png') for s in ('in', 'out'))
    os.makedirs(os.path.dirname(src), exist_ok=True)
    im.save(src)
    art_style.upscale(model, src, dst)
    return Image.open(dst).convert('RGB').resize((im.width * K, im.height * K), Image.LANCZOS)


def sdxl(im, out_dir):
    """The area crop through art/style.json's area job: Lanczos to ~1024 px, repainted, back to 3x."""
    import art_style
    src = os.path.join(out_dir, 'sdxl_input.png')
    im.resize((im.width * K, im.height * K), Image.LANCZOS).save(src)
    j = art_style.job('area')
    j['denoise'] = 0.3
    dst = os.path.join(out_dir, 'sdxl_output.png')
    art_style.run(j, dst, src)
    return Image.open(dst).convert('RGB').resize((im.width * K, im.height * K), Image.LANCZOS)


def sheet(name, images, results, zoom, out_dir):
    """Rows: the samples; columns: the methods, each at 3x (times ZOOM, nearest, for small art)."""
    cols = list(results)
    cw = max(r.width for res in results.values() for r in res) * zoom
    rh = [max(results[c][i].height for c in cols) * zoom for i in range(len(images))]
    pad, top = 8, 22
    s = Image.new('RGB', (len(cols) * (cw + pad) + pad, top + sum(h + pad for h in rh) + pad), (24, 24, 24))
    d = ImageDraw.Draw(s)
    for ci, c in enumerate(cols):
        d.text((pad + ci * (cw + pad), 5), c + (f'  (shown {zoom}x)' if zoom > 1 and ci == 0 else ''), fill=(230, 230, 230))
    y = top
    for i in range(len(images)):
        for ci, c in enumerate(cols):
            r = results[c][i]
            s.paste(r.resize((r.width * zoom, r.height * zoom), Image.NEAREST), (pad + ci * (cw + pad), y))
        y += rh[i] + pad
    path = os.path.join(out_dir, f'{name}.png')
    s.save(path)
    return path


def main(argv):
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(paths.MAIN, 'build', 'art-trial')
    os.makedirs(out, exist_ok=True)
    groups = {g: ([load_rgb(os.path.join(IMG, f)) for f in files], z) for g, (files, z) in GROUPS.items()}
    groups = {'area_tiles': ([area_crop()], 1), **groups}   # SDXL first: loading its checkpoint after the ESRGAN
    # jobs failed twice in ComfyUI ('HostBuffer.read_file_slice failed', 2026-12-11), before them it loads fine
    for g, (images, zoom) in groups.items():
        results = {m: [fn(im) for im in images] for m, fn in METHODS.items()}
        painted = [sdxl(images[0], out)] if g == 'area_tiles' and '--sdxl' in argv else None
        if '--esrgan' in argv:
            for m, model in ESRGAN.items():
                results[m] = [esrgan(model, im, out) for im in images]
        if painted:
            results['sdxl (art/style.json)'] = painted
        print(sheet(g, images, results, zoom, out), f'({len(images)} images x {len(results)} methods)')


if __name__ == '__main__':
    main(sys.argv[1:])
