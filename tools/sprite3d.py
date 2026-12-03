"""Rendered sprite frames (tools/blender/render_sprites.py) -> GemRB creature animation BAMs, avatars.2da TYPE 9.

usage: sprite3d.py bam <frames dir> <out dir> [--prefix D3HM]
       sprite3d.py install <out dir> <game override dir> [--anim 0x7F00] [--prefix D3HM]

bam: one shared 256-colour palette (0 transparent, 1 shadow, the rest quantized from every frame), each frame
cropped to its opaque pixels with the feet (frames.json "anchor") as the BAM centre, identical frames stored once,
and one BAM per IE_ANI_TWO_FILES_3 stance file (CharAnimations::AddMMRSuffix, see the asset-creation reference):
<prefix><suffix>.BAM for orientations 0-9 and <prefix><suffix>E.BAM for 10-15, each with the 8 direction cycles
(cycle = orient / 2). Stances the render has no sequence for reuse the nearest one (table STANCES).
install: copies the BAMs into a built game's override and adds or replaces the avatars.2da row for --anim.
"""
import argparse, json, os, shutil, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from ie import formats as F

ALPHA_MIN = 128     # a pixel at least this opaque is drawn, the rest is transparent (BAMv1 has no alpha)
DIRS = 8
# stance file suffix -> (rendered sequence, frame order: 'fwd', 'rev' or 'last')
STANCES = {
    'A1': ('attack', 'fwd'), 'A2': ('attack', 'fwd'), 'A4': ('attack', 'fwd'),
    'SD': ('stand', 'fwd'), 'SC': ('stand', 'fwd'),
    'CA': ('cast', 'fwd'), 'SP': ('cast', 'fwd'),
    'GH': ('hit', 'fwd'),
    'DE': ('die', 'fwd'), 'GU': ('die', 'rev'), 'SL': ('die', 'last'), 'TW': ('die', 'last'),
    'WK': ('walk', 'fwd'),
}


def load(frames_dir):
    info = json.load(open(os.path.join(frames_dir, 'frames.json'), encoding='utf-8'))
    imgs = {}
    for seq, n in info['seqs'].items():
        for d in range(DIRS):
            for k in range(n):
                im = Image.open(os.path.join(frames_dir, f'{seq}_d{d}_{k:02d}.png')).convert('RGBA')
                imgs[seq, d, k] = np.asarray(im)
    return info, imgs


def palette(imgs):
    """254 colours quantized from every opaque pixel -> (pal list of 256 rgb, PIL palette image)."""
    px = np.concatenate([a[a[..., 3] >= ALPHA_MIN][:, :3] for a in imgs.values()])
    strip = Image.fromarray(px.reshape(1, -1, 3).astype(np.uint8), 'RGB')
    q = strip.quantize(colors=254, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    flat = q.getpalette()[:254 * 3]
    flat += [0, 0, 0] * (254 - len(flat) // 3)
    rgb = [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
    pal = [(0, 255, 0), (0, 0, 0)] + rgb
    pimg = Image.new('P', (1, 1))
    pimg.putpalette([c for t in rgb for c in t] + [0] * (768 - 3 * len(rgb)))
    return pal, pimg


def to_frame(a, pimg, anchor):
    """RGBA array -> (indexed crop, cx, cy) or None when fully transparent."""
    mask = a[..., 3] >= ALPHA_MIN
    if not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb = Image.fromarray(np.ascontiguousarray(a[y0:y1, x0:x1, :3]), 'RGB')
    idx = np.asarray(rgb.quantize(palette=pimg, dither=Image.Dither.NONE), np.uint8) + 2
    idx = np.where(mask[y0:y1, x0:x1], idx, 0).astype(np.uint8)
    return idx, int(anchor[0] - x0), int(anchor[1] - y0)


def build(frames_dir, out_dir, prefix):
    info, imgs = load(frames_dir)
    pal, pimg = palette(imgs)
    frames, seen, fid = [], {}, {}
    for key, a in imgs.items():
        f = to_frame(a, pimg, info['anchor'])
        if f is None:
            f = (np.zeros((1, 1), np.uint8), 0, 0)
        sig = (f[0].tobytes(), f[0].shape, f[1], f[2])
        if sig not in seen:
            seen[sig] = len(frames)
            frames.append(f)
        fid[key] = seen[sig]
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for suffix, (seq, order) in STANCES.items():
        n = info['seqs'][seq]
        ks = {'fwd': list(range(n)), 'rev': list(range(n - 1, -1, -1)), 'last': [n - 1]}[order]
        # only the frames this file uses, renumbered
        used = sorted({fid[seq, d, k] for d in range(DIRS) for k in ks})
        remap = {g: i for i, g in enumerate(used)}
        cycles = [[remap[fid[seq, d, k]] for k in ks] for d in range(DIRS)]
        data = F.write_bam([frames[g] for g in used], cycles, pal)
        for name in (prefix + suffix, prefix + suffix + 'E'):
            with open(os.path.join(out_dir, name + '.BAM'), 'wb') as f:
                f.write(data)
            written.append(name)
    h = max(fr[0].shape[0] for fr in frames)
    print(f'{len(written)} BAMs in {out_dir}: {len(frames)} distinct frames, tallest {h} px, prefix {prefix}')


def install(out_dir, override, anim, prefix):
    n = 0
    for name in os.listdir(out_dir):
        if name.upper().startswith(prefix) and name.upper().endswith('.BAM'):
            shutil.copy2(os.path.join(out_dir, name), os.path.join(override, name))
            n += 1
    path = os.path.join(override, 'avatars.2da')
    lines = open(path, encoding='latin-1').read().rstrip('\n').split('\n')
    key = f'0x{anim:04x}'
    row = f'{key}     {prefix:<10} {prefix:<10} {prefix:<10} {prefix:<10} 9          1          1          *'
    lines = [l for l in lines if l.split()[:1] != [key] and l.lower().split()[:1] != [key]]
    lines.append(row)
    open(path, 'w', encoding='latin-1', newline='\n').write('\n'.join(lines) + '\n')
    print(f'installed {n} BAMs and avatars.2da row {key} (TYPE 9) into {override}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['bam', 'install'])
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--prefix', default='D3HM')
    ap.add_argument('--anim', default='0x7F00')
    a = ap.parse_args()
    if a.cmd == 'bam':
        build(a.src, a.dst, a.prefix.upper())
    else:
        install(a.src, a.dst, int(a.anim, 0), a.prefix.upper())


if __name__ == '__main__':
    main()
