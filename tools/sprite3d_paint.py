"""sprite3d-sd-textures: paint a figure's views in ComfyUI and turn them into detail maps for render_sprites.py.

usage: sprite3d_paint.py hints  <views dir>                      ControlNet hints from paint_views.py's views
       sprite3d_paint.py paint  <views dir> --subject TEXT       SDXL paints each view (ComfyUI must be running)
       sprite3d_paint.py standin <views dir>                     a fake paint (noise on the role colours), to
                                                                  check the chain without ComfyUI
       sprite3d_paint.py detail <views dir> [--sigma PX]          paint -> greyscale detail maps
       sprite3d_paint.py sheet  <views dir> <out png>            hints, paint and detail of every view

<views dir> is a tools/blender/paint_views.py output (views.json, depth_/normal_/id_<view>.png). Writes into it:
  hint_depth_<view>.png  near bright, far dark, the background black (the ControlNet depth convention)
  paint_<view>.png       the painted view (paint: art_style.py's 'texture' job, the union ControlNet in depth
                         mode on the hint, IP-Adapter on the style references; standin: a fake)
  detail_<view>.png      16-bit grey, 0.5 = unchanged: the paint's luminance divided by its own blur within each
                         clown-colour role region (sigma px), clamped to 0.5..1.5 and halved. The division keeps
                         only the small-scale wear (dirt, scuffs, folds): the painted light and the paint's
                         colours are dropped, since render_sprites.py lights the figure itself and the clown
                         palette recolours every role. Outside the figure 0.5.
Then: render_sprites.py ... --paint <views dir>.
"""
import json, os, sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load(d):
    info = json.load(open(os.path.join(d, 'views.json'), encoding='utf-8'))
    return info, [v['name'] for v in info['views']]


def mask_roles(d, name, info):
    """-> (mask bool HxW, role index HxW, -1 outside)"""
    idm = np.asarray(Image.open(os.path.join(d, f'id_{name}.png')).convert('RGBA')).astype(int)
    mask = idm[..., 3] > 127
    role = np.full(mask.shape, -1)
    for i, rgb in enumerate(info['role_rgb']):
        role[mask & (np.abs(idm[..., :3] - np.array(rgb)).sum(-1) < 60)] = i
    return mask, role


def depth(d, name):
    return np.asarray(Image.open(os.path.join(d, f'depth_{name}.png'))).astype(np.float64) / 65535


def blur(a, sigma):
    """Gaussian-like blur: three box passes per axis (numpy only), edges clamped."""
    r = max(1, int(round(sigma * 0.93)))       # three boxes of width 2r+1 ~ a Gaussian of sigma
    for axis in (0, 1):
        for _ in range(3):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis)
            a = (np.take(c, range(2 * r + 1, c.shape[axis]), axis) - np.take(c, range(0, c.shape[axis] - 2 * r - 1), axis)) / (2 * r + 1)
    return a


def hints(d):
    info, names = load(d)
    for n in names:
        mask, _ = mask_roles(d, n, info)
        z = depth(d, n)
        lo, hi = z[mask].min(), z[mask].max()
        h = np.where(mask, 1.0 - 0.8 * (z - lo) / max(hi - lo, 1e-6), 0.0)    # nearest 1.0, farthest 0.2
        Image.fromarray((h * 255).astype(np.uint8)).convert('RGB').save(os.path.join(d, f'hint_depth_{n}.png'))
    print('HINTS', d, ' '.join(names))


def paint(d, subject):
    import art_style
    info, names = load(d)
    spec = art_style.load()
    url = spec['comfyui']['url']
    probs = art_style.check(spec)
    if probs:
        sys.exit('\n'.join(probs))
    for n in names:
        j = art_style.job('texture', subject, spec)
        j['prompt'] = f'{subject}, seen from the {n}, full body, standing, ' + j['view_prompt'].format(
            light=spec['light']['prompt'], palette=spec['palette']['keywords'])
        j['controlnet_type'], j['controlnet_preprocess'] = 'depth', None
        refs = [art_style._upload(url, p) for p in j['style_refs']] if j['ipadapter_weight'] > 0 else []
        ctl = art_style._upload(url, os.path.join(d, f'hint_depth_{n}.png'))
        secs = art_style.run_graph(url, art_style.graph(j, None, refs, control=ctl),
                                   os.path.join(d, f'paint_{n}.png'), 600)
        print('PAINTED', n, f'{secs:.1f} s')


def standin(d):
    """Role colours, lit from the normal map, with mottled patches and scuffs: what a painted view gives,
    different per view (as SDXL's views would be), only to check projection, detail maps and recolouring."""
    info, names = load(d)
    for k, n in enumerate(names):
        mask, role = mask_roles(d, n, info)
        nrm = np.asarray(Image.open(os.path.join(d, f'normal_{n}.png')).convert('RGB')).astype(float) / 127.5 - 1
        col = np.full(mask.shape + (3,), 0.5)
        tone = ((0.6, 0.6, 0.6), (0.3, 0.4, 0.25), (0.45, 0.3, 0.15), (0.6, 0.4, 0.3), (0.3, 0.2, 0.12),
                (0.4, 0.35, 0.25), (0.15, 0.1, 0.08))
        for i, t in enumerate(tone):
            col[role == i] = t
        light = 0.65 + 0.35 * np.clip(nrm[..., 1] * 0.7 - nrm[..., 0] * 0.3 + nrm[..., 2] * 0.5, -1, 1)
        rng = np.random.default_rng(1000 + k)
        patches = blur(rng.standard_normal(mask.shape), 18)
        scuffs = blur(rng.standard_normal(mask.shape), 3)
        wear = 1 + 4.0 * patches / patches.std() * 0.08 + scuffs / scuffs.std() * 0.07
        img = np.clip(col * (light * wear)[..., None], 0, 1)
        img[~mask] = 0.55
        Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(d, f'paint_{n}.png'))
    print('STANDIN', d, ' '.join(names))


def detail(d, sigma=24.0):
    info, names = load(d)
    for n in names:
        mask, role = mask_roles(d, n, info)
        p = Image.open(os.path.join(d, f'paint_{n}.png')).convert('RGB').resize(mask.shape[::-1], Image.LANCZOS)
        lum = np.asarray(p).astype(float) @ np.array([0.299, 0.587, 0.114]) / 255 + 1e-3
        out = np.ones(mask.shape)
        for i in range(len(info['roles'])):
            m = (role == i).astype(float)
            if m.sum() < 16:
                continue
            base = blur(lum * m, sigma) / np.maximum(blur(m, sigma), 1e-6)
            out[role == i] = (lum / np.maximum(base, 1e-3))[role == i]
        g = np.clip(out, 0.5, 1.5) / 2
        Image.fromarray((g * 65535).astype(np.uint16)).save(os.path.join(d, f'detail_{n}.png'))
        print('DETAIL', n, 'spread (std) %.3f' % out[mask].std())


def sheet(d, out_png, cell=256):
    _, names = load(d)
    rows = [('hint_depth', 'RGB'), ('paint', 'RGB'), ('detail', 'I')]
    s = Image.new('RGB', (cell * len(names), cell * len(rows)), (40, 40, 40))
    for y, (kind, _) in enumerate(rows):
        for x, n in enumerate(names):
            f = os.path.join(d, f'{kind}_{n}.png')
            if not os.path.exists(f):
                continue
            im = Image.open(f)
            if kind == 'detail':
                im = Image.fromarray((np.asarray(im).astype(float) / 257).astype(np.uint8))
            s.paste(im.convert('RGB').resize((cell, cell), Image.LANCZOS), (x * cell, y * cell))
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    s.save(out_png)
    print('SHEET', out_png)


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    cmd, d = a[0], a[1]

    def arg(name, default):
        return a[a.index(name) + 1] if name in a else default
    if cmd == 'hints':
        hints(d)
    elif cmd == 'paint':
        paint(d, arg('--subject', 'a desert warrior in worn cloth and leather'))
    elif cmd == 'standin':
        standin(d)
    elif cmd == 'detail':
        detail(d, float(arg('--sigma', 24)))
    elif cmd == 'sheet':
        sheet(d, a[2])
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
