"""Crop or downscale screenshots and sprite montages before reading them into context.

  imgcrop.py SRC --info
  imgcrop.py SRC --crop x,y,w,h [-o OUT]
  imgcrop.py SRC --scale 0.5 [-o OUT]
  imgcrop.py SRC --max-dim 640 [-o OUT]

Flags can be combined (crop is applied before scale / max-dim). Without -o, writes
<stem>_crop<ext> next to SRC. Prints original/output dimensions and estimated image
tokens (~ w*h/750 after the 1568 px longest-side cap).
"""
import argparse
import os
import sys


def est_tokens(w, h, cap=1568):
    if w <= 0 or h <= 0:
        return 0
    m = max(w, h)
    if m > cap:
        s = cap / m
        w, h = max(1, round(w * s)), max(1, round(h * s))
    return max(1, (w * h + 749) // 750)


def parse_crop(spec):
    parts = [int(p.strip()) for p in spec.split(',')]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError('--crop expects x,y,w,h')
    x, y, w, h = parts
    if w <= 0 or h <= 0:
        raise argparse.ArgumentTypeError('--crop width and height must be > 0')
    return x, y, w, h


def transform(im, crop=None, scale=None, max_dim=None, nearest=False):
    from PIL import Image
    out = im
    if crop is not None:
        x, y, w, h = crop
        x0 = max(0, min(out.width - 1, x))
        y0 = max(0, min(out.height - 1, y))
        x1 = max(x0 + 1, min(out.width, x + w))
        y1 = max(y0 + 1, min(out.height, y + h))
        out = out.crop((x0, y0, x1, y1))
    if scale is not None and scale != 1.0:
        if scale <= 0:
            raise ValueError('--scale must be > 0')
        nw = max(1, round(out.width * scale))
        nh = max(1, round(out.height * scale))
        flt = Image.NEAREST if (nearest or scale > 1.0) else Image.LANCZOS
        out = out.resize((nw, nh), flt)
    if max_dim is not None and max(out.width, out.height) > max_dim:
        if max_dim <= 0:
            raise ValueError('--max-dim must be > 0')
        s = max_dim / max(out.width, out.height)
        nw = max(1, round(out.width * s))
        nh = max(1, round(out.height * s))
        flt = Image.NEAREST if nearest else Image.LANCZOS
        out = out.resize((nw, nh), flt)
    return out


def default_out(src):
    stem, ext = os.path.splitext(src)
    return f'{stem}_crop{ext or ".png"}'


def main(argv=None):
    ap = argparse.ArgumentParser(description='Crop or downscale an image for visual inspection.')
    ap.add_argument('src', help='Input image path')
    ap.add_argument('-o', '--out', help='Output image path (default: <stem>_crop<ext>)')
    ap.add_argument('--crop', type=parse_crop, help='Crop box x,y,w,h in pixels')
    ap.add_argument('--scale', type=float, help='Scale factor (e.g. 0.5 for half-size)')
    ap.add_argument('--max-dim', type=int, help='Downscale so longest side <= N px')
    ap.add_argument('--nearest', action='store_true', help='Use nearest-neighbour resampling')
    ap.add_argument('--info', action='store_true', help='Print dimensions and token estimate only')
    a = ap.parse_args(argv)

    from PIL import Image
    im = Image.open(a.src)
    w0, h0 = im.size
    t0 = est_tokens(w0, h0)

    if a.info:
        print(f'{a.src}: {w0}x{h0} (~{t0} tok)')
        return 0

    if a.crop is None and a.scale is None and a.max_dim is None:
        ap.error('specify at least one of --crop, --scale, --max-dim, or --info')

    res = transform(im, crop=a.crop, scale=a.scale, max_dim=a.max_dim, nearest=a.nearest)
    out_path = a.out or default_out(a.src)
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    res.save(out_path)
    w1, h1 = res.size
    t1 = est_tokens(w1, h1)
    saved = t0 - t1
    pct = (100.0 * saved / t0) if t0 else 0.0
    print(f'{out_path}: {w1}x{h1} (~{t1} tok) from {w0}x{h0} (~{t0} tok), saved {saved} tok ({pct:.0f}%)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
