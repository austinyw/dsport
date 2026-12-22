"""Enlarge the painted DS1 areas (art/area_art/ds1/scale) to their size in the game (ds1-painted-resolution).

    python tools/area_enlarge.py esrgan 09 0b 28 [--out DIR]             Real-ESRGAN x4plus, 4x (cached per picture)
    python tools/area_enlarge.py repaint 09 0b 28 [--spot]               SDXL over overlapping sections of the 4x picture
    python tools/area_enlarge.py compare 09 0b 28                        sheets with the party, every method made so far
    python tools/area_enlarge.py final 09=4096x3136 28=5992x4200 [--method esrgan|lanczos|repaint] [--out DIR]

ID is the scene's file name part (09, 0b, 0b_house01). Every step does the 2pm and the night picture with the same
sections, seed and size, so a pair that lines up before still does; `final` prints the day/night offset it measured
before and after (`offset`, in painting px).

esrgan needs no server: it runs this file once under ComfyUI's own Python (torch, spandrel) on the installed model.
repaint --spot does only the part `compare` shows. repaint queues graphs on the local ComfyUI, so the user must have started run_nvidia_gpu.bat.
Working pictures go to the main checkout's build/area-enlarge/ (they are large; nothing there is tracked).
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'art', 'area_art', 'ds1', 'scale')
LIGHTS = ('2pm', 'night')
MODEL = 'RealESRGAN_x4plus.pth'
SECTION, OVERLAP = 1024, 192            # repaint: section size and shared border, px of the 4x picture
PROMPT = {'2pm': 'desert daylight, short soft shadows', 'night': 'moonlit night, muted colours, few wall torches'}


def style():
    """art_style reading main's art/style.json (untracked, so a worktree has none)."""
    import art_style
    import paths
    art_style.SPEC = os.path.join(paths.MAIN, 'art', 'style.json')
    return art_style


def source(scene, light):
    return os.path.join(SRC, f'region-{scene}-{light}.png')


def sections(size, step, side):
    """Start positions of SIDE px sections every STEP px that cover SIZE (the last one is moved in to fit)."""
    if size <= side:
        return [0]
    return [*range(0, size - side, step), size - side]


def ramp(h, w, border, edges):
    """Blend weight of one section: rises over BORDER px on each side that has a neighbour (l, t, r, b)."""
    def axis(n, lo, hi):
        a = np.ones(n, np.float32)
        r = (np.arange(border, dtype=np.float32) + 0.5) / border
        if lo:
            a[:border] = np.minimum(a[:border], r)
        if hi:
            a[-border:] = np.minimum(a[-border:], r[::-1])
        return a
    left, top, right, bottom = edges
    return np.outer(axis(h, top, bottom), axis(w, left, right))[..., None]


def esrgan_worker(model_path, pairs):
    """Runs under ComfyUI's Python: 4x every SRC in PAIRS (src, dst, ...) in 384 px tiles that share 32 px."""
    import torch
    from spandrel import ModelLoader
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    net = ModelLoader().load_from_file(model_path).to(dev).eval()
    k, side, pad = net.scale, 384, 32
    for src, dst in zip(pairs[::2], pairs[1::2]):
        a = np.asarray(Image.open(src).convert('RGB'), np.float32) / 255
        h, w = a.shape[:2]
        out, wsum = np.zeros((h * k, w * k, 3), np.float32), np.zeros((h * k, w * k, 1), np.float32)
        for y in sections(h, side - pad, side):
            for x in sections(w, side - pad, side):
                t = torch.from_numpy(a[y:y + side, x:x + side].transpose(2, 0, 1)[None].copy()).to(dev)
                with torch.inference_mode():
                    r = net(t)[0].float().clamp(0, 1).cpu().numpy().transpose(1, 2, 0)
                m = ramp(*r.shape[:2], pad * k, (x > 0, y > 0, x + side < w, y + side < h))
                sl = np.s_[y * k:y * k + r.shape[0], x * k:x * k + r.shape[1]]
                out[sl] += r * m
                wsum[sl] += m
        Image.fromarray((out / wsum * 255 + 0.5).astype(np.uint8)).save(dst)
        print('4x', os.path.basename(src), '->', dst)


def esrgan(scenes, out):
    """The 4x pictures of SCENES as OUT/<scene>-<light>-x4.png; those already newer than their source are kept."""
    jobs = []
    for s in scenes:
        for light in LIGHTS:
            src, dst = source(s, light), os.path.join(out, f'{s}-{light}-x4.png')
            if not (os.path.exists(dst) and os.path.getmtime(dst) > os.path.getmtime(src)):
                jobs += [src, dst]
    if jobs:
        root = style().load()['comfyui']['root']
        subprocess.run([os.path.join(root, 'python_embeded', 'python.exe'), '-s', os.path.abspath(__file__), '--worker',
                        os.path.join(root, 'ComfyUI', 'models', 'upscale_models', MODEL), *jobs], check=True)


def repaint(scene, light, out, spot=False, denoise=0.3):
    """The 4x picture repainted by SDXL in overlapping sections (low denoise, edges held by ControlNet), blended.
    SPOT: only the sections around the comparison's spot, into <scene>-<light>-spot.png."""
    art_style = style()
    whole = big = Image.open(os.path.join(out, f'{scene}-{light}-x4.png')).convert('RGB')
    if spot:
        side = 2 * SECTION - OVERLAP                    # four sections, so the joins show too
        x0, y0 = (max(0, min(c * 4 - side // 2, n - side)) for c, n in zip(SPOTS[scene][0], whole.size))
        big = whole.crop((x0, y0, x0 + side, y0 + side))
    a = np.asarray(big, np.float32)
    h, w = a.shape[:2]
    acc, wsum = np.zeros_like(a), np.zeros((h, w, 1), np.float32)
    j = art_style.job('area', subject=PROMPT[light])
    j['denoise'] = denoise
    tmp = os.path.join(out, 'tmp')
    os.makedirs(tmp, exist_ok=True)
    for y in sections(h, SECTION - OVERLAP, SECTION):
        for x in sections(w, SECTION - OVERLAP, SECTION):
            src, dst = (os.path.join(tmp, f'{scene}-{light}-{x}-{y}-{n}.png') for n in ('in', 'out'))
            sec = big.crop((x, y, min(x + SECTION, w), min(y + SECTION, h)))
            sec.save(src)
            art_style.run(j, dst, src)
            r = np.asarray(Image.open(dst).convert('RGB').resize(sec.size, Image.LANCZOS), np.float32)
            m = ramp(*r.shape[:2], OVERLAP, (x > 0, y > 0, x + SECTION < w, y + SECTION < h))
            acc[y:y + r.shape[0], x:x + r.shape[1]] += r * m
            wsum[y:y + r.shape[0], x:x + r.shape[1]] += m
    im = Image.fromarray((acc / wsum + 0.5).astype(np.uint8))
    if spot:
        whole.paste(im, (x0, y0))
        im = whole
    dst = os.path.join(out, f'{scene}-{light}-{"spot" if spot else "repaint"}.png')
    im.save(dst)
    print('repainted', dst)


def offset(day, night, side=256):
    """Day/night misalignment: phase correlation of edge strength per SIDE px block. -> (median, 90th percentile)
    distance in px, over the blocks with a clear match."""
    def edges(im):
        g = np.asarray(im.convert('L'), np.float32)
        gy, gx = np.gradient(np.log1p(g))
        return np.hypot(gx, gy)
    a, b = edges(day), edges(night)
    win = np.outer(np.hanning(side), np.hanning(side))
    found = []
    for y in range(0, a.shape[0] - side + 1, side // 2):
        for x in range(0, a.shape[1] - side + 1, side // 2):
            p, q = (np.fft.rfft2((m[y:y + side, x:x + side] - m[y:y + side, x:x + side].mean()) * win) for m in (a, b))
            c = p * np.conj(q)
            c = np.fft.irfft2(c / np.maximum(np.abs(c), 1e-9), (side, side))
            i, k = np.unravel_index(c.argmax(), c.shape)
            if c.max() > 8 * c.std():
                found.append(np.hypot(min(i, side - i), min(k, side - k)))
    return (float(np.median(found)), float(np.percentile(found, 90)), len(found)) if found else (None, None, 0)


def final(scene, size, method, work, out):
    """The pair of SCENE at SIZE by METHOD, in OUT under the source's file names."""
    os.makedirs(out, exist_ok=True)
    before, after = [], []
    for light in LIGHTS:
        src = Image.open(source(scene, light)).convert('RGB')
        big = src if method == 'lanczos' else Image.open(
            os.path.join(work, f'{scene}-{light}-{"x4" if method == "esrgan" else "repaint"}.png'))
        im = big.resize(size, Image.LANCZOS)
        im.save(os.path.join(out, f'region-{scene}-{light}.png'), optimize=True)
        before.append(src)
        after.append(im.resize(src.size, Image.BOX))
    print(f'{scene}: {src.width}x{src.height} -> {size[0]}x{size[1]} ({size[0] / src.width:.2f}x), {method};'
          f' day/night offset px (median, p90, blocks) {offset(*before)} -> {offset(*after)}')


# The sheets' spots: painting px the party stands at. A scene drawn turned (28) has no crop size: at world scale S its
# painting is enlarged 2*S times, which gives a DS cell the same area on screen as a top-down one (48x48 px at 3).
SPOTS = {'09': ((905, 600), (2048, 1568)), '0b': ((693, 412), (2048, 1568)), '28': ((660, 612), None)}
PARTY = [('DPC00', 0, (-26, 4)), ('DPC08', 4, (4, -6)), ('DPC01', 8, (30, 10)), ('DPC12', 1, (2, 24))]  # frame, DS px


def figure(path, frame):
    """Frame FRAME of a BAM -> (RGBA array, hotspot x, y)."""
    from ui_art import read_bam
    with open(path, 'rb') as f:
        frames, _, pal, key = read_bam(f.read())
    a, ax, ay = frames[frame]
    return np.dstack([np.array(pal, np.uint8)[a], np.where(a == key, 0, 255).astype(np.uint8)]), ax, ay


def compare(scene, work):
    """Sheets of SCENE in WORK/compare, unscaled pixels with the party (main's DS figures) at each world scale."""
    from PIL import ImageDraw, ImageFont
    import paths
    (cx, cy), crop = SPOTS[scene]
    font = ImageFont.truetype('arial.ttf', 18)
    figures = os.path.join(paths.MAIN, 'work', 'ds1', 'merged', 'bin', 'override')

    def size(s):
        w, h = Image.open(source(scene, '2pm')).size
        return (round(crop[0] * s), round(crop[1] * s)) if crop else (round(w * 2 * s), round(h * 2 * s))

    def pane(light, s, method, w, h):
        pw, ph = Image.open(source(scene, light)).size
        src = Image.open(source(scene, light) if method == 'lanczos'
                         else os.path.join(work, f'{scene}-{light}-{method}.png')).convert('RGB')
        kx, ky = size(s)[0] / src.width, size(s)[1] / src.height
        x, y = cx * size(s)[0] / pw - w / 2, cy * size(s)[1] / ph - h / 2
        im = src.resize((w, h), Image.LANCZOS, (x / kx, y / ky, (x + w) / kx, (y + h) / ky))
        for name, frame, (dx, dy) in sorted(PARTY, key=lambda p: p[2][1]):
            f, ax, ay = figure(os.path.join(figures, name + 'G1.BAM'), frame)
            q = Image.fromarray(f[::3, ::3])                    # the BAMs are 3x nearest: back to DS px
            q = q.resize((round(q.width * s), round(q.height * s)), Image.NEAREST)
            im.paste(q, (round(w / 2 + (dx - ax / 3) * s), round(h / 2 + (dy - ay / 3) * s)), q)
        return im

    def sheet(name, cells, w, h, cols):
        im = Image.new('RGB', (cols * (w + 8) - 8, -(-len(cells) // cols) * (h + 34)), (20, 20, 20))
        d = ImageDraw.Draw(im)
        for i, (label, light, s, method) in enumerate(cells):
            x, y = i % cols * (w + 8), i // cols * (h + 34)
            d.text((x + 6, y + 6), f'{scene.upper()} {light}: {label}, {"x".join(map(str, size(s)))}', (255,) * 3, font)
            im.paste(pane(light, s, method, w, h), (x, y + 34))
        os.makedirs(os.path.join(work, 'compare'), exist_ok=True)
        im.save(os.path.join(work, 'compare', f'{scene}-{name}.png'))
        print('sheet', os.path.join(work, 'compare', f'{scene}-{name}.png'))
    ways = [('A scale 3, plain resize', 3, 'lanczos'), ('B scale 3, upscaler', 3, 'x4'), ('C scale 2, upscaler', 2, 'x4')]
    if all(os.path.exists(os.path.join(work, f'{scene}-{t}-spot.png')) for t in LIGHTS):
        ways += [('D scale 3, repainted', 3, 'spot'), ('E scale 2, repainted', 2, 'spot')]
    sheet('closeup', [(n, t, s, m) for t in LIGHTS for n, s, m in ways], 620, 520, len(ways))
    sheet('screen', [(f'scale {s}, upscaler, one 1920x1080 screen', '2pm', s, 'x4') for s in (3, 2)], 1920, 1080, 1)


def main():
    if sys.argv[1:2] == ['--worker']:
        return esrgan_worker(sys.argv[2], sys.argv[3:])
    sys.path.insert(0, HERE)
    import paths
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('step', choices=('esrgan', 'repaint', 'final', 'compare'))
    ap.add_argument('scenes', nargs='+', help='scene IDs; for final ID=WIDTHxHEIGHT')
    ap.add_argument('--method', choices=('esrgan', 'lanczos', 'repaint'), default='esrgan')
    ap.add_argument('--spot', action='store_true', help='repaint only the part that compare shows')
    ap.add_argument('--denoise', type=float, default=0.3)
    ap.add_argument('--work', default=os.path.join(paths.MAIN, 'build', 'area-enlarge'))
    ap.add_argument('--out', help='final: output folder (default WORK/final)')
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    names = [s.split('=')[0] for s in a.scenes]
    if a.method != 'lanczos':
        esrgan(names, a.work)
    if a.step == 'repaint':
        for s in names:
            for light in LIGHTS:
                repaint(s, light, a.work, a.spot, a.denoise)
    if a.step == 'compare':
        for s in names:
            compare(s, a.work)
    if a.step == 'final':
        for s in a.scenes:
            name, size = s.split('=')
            final(name, tuple(map(int, size.split('x'))), a.method, a.work, a.out or os.path.join(a.work, 'final'))


if __name__ == '__main__':
    main()
