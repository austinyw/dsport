"""Rendered sprite frames (tools/blender/render_sprites.py) -> GemRB creature animation BAMs, avatars.2da TYPE 9.

usage: sprite3d.py bam <frames dir> <out dir> [--prefix D3HM] [--free-palette]
       sprite3d.py install [<bam dir> [<game override dir>]]   (defaults: paths.SPRITE3D, paths.OVR)
       sprite3d.py sheet <frames dir> <out png>   (contact sheet: a row per sequence and direction 0, 1, 2, 4)

bam: one shared 256-colour palette. With a role pass in the frames (frames.json "roles", <frame>_id.png) it is
the IE clown-colour layout (see CLOWN_BASE): every pixel goes to its material role's 12-shade range by its lit
luminance, so GemRB recolours the figure from the CRE's colour stats (sprite3d.json "palette": 0). Without one,
or with --free-palette: 0 transparent, 1 shadow, the rest quantized from every frame ("palette": 1). Each frame
cropped to its opaque pixels with the feet (frames.json "anchor") as the BAM centre, identical frames stored once,
and one BAM per IE_ANI_TWO_FILES_3 stance file (CharAnimations::AddMMRSuffix, see the asset-creation reference):
<prefix><suffix>.BAM for orientations 0-9 and <prefix><suffix>E.BAM for 10-15, each with the 8 direction cycles
(cycle = orient / 2). Each stance has its own sequence (table STANCES; FALLBACK for older renders); HIDE loads
the bare prefix (and <prefix>E), written as the stand cycle.
Which animation ids use which rendered prefix is the table gemrb/sprite3d.json. build_game.py calls add_to_game()
after writing avatars.2da: for every table entry whose BAMs are all in the BAM dir (paths.SPRITE3D) it copies
them into override and adds the TYPE 9 avatars.2da row; an entry without BAMs is skipped, so the DS sprites stay.
install: the same, into an already built game (no rebuild after a re-render).
"""
import argparse, json, os, shutil, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from ie import formats as F
import paths

TABLE = os.path.join(paths.SRC, 'sprite3d.json')

ALPHA_MIN = 128     # a pixel at least this opaque is drawn, the rest is transparent (BAMv1 has no alpha)
DIRS = 8
# stance file suffix -> (rendered sequence, frame order: 'fwd', 'rev' or 'last')
STANCES = {
    'A1': ('attack', 'fwd'), 'A2': ('jab', 'fwd'), 'A4': ('shoot', 'fwd'),
    'SD': ('stand', 'fwd'), 'SC': ('headturn', 'fwd'),
    'CA': ('conjure', 'fwd'), 'SP': ('cast', 'fwd'),
    'GH': ('hit', 'fwd'),
    'DE': ('die', 'fwd'), 'GU': ('getup', 'fwd'), 'SL': ('sleep', 'fwd'), 'TW': ('twitch', 'fwd'),
    'WK': ('walk', 'fwd'),
    '': ('stand', 'fwd'),           # HIDE: no suffix
}
# a render without a stance's own sequence (the pilot's six, or a --seq subset) reuses the nearest one
FALLBACK = {'headturn': ('stand', 'fwd'), 'jab': ('attack', 'fwd'), 'shoot': ('attack', 'fwd'),
            'conjure': ('cast', 'fwd'), 'getup': ('die', 'rev'), 'sleep': ('die', 'last'), 'twitch': ('die', 'last')}


def load(frames_dir, tag=''):
    info = json.load(open(os.path.join(frames_dir, 'frames.json'), encoding='utf-8'))
    imgs = {}
    for seq, n in info['seqs'].items():
        for d in range(DIRS):
            for k in range(n):
                im = Image.open(os.path.join(frames_dir, f'{seq}_d{d}_{k:02d}{tag}.png')).convert('RGBA')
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
    """RGBA array -> (indexed crop, cx, cy) or None when fully transparent. pimg: a PIL palette image to
    quantize to (indices + 2), or a full-size index array already computed (clown colours)."""
    mask = a[..., 3] >= ALPHA_MIN
    if not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    if isinstance(pimg, np.ndarray):
        idx = pimg[y0:y1, x0:x1]
    else:
        rgb = Image.fromarray(np.ascontiguousarray(a[y0:y1, x0:x1, :3]), 'RGB')
        idx = np.asarray(rgb.quantize(palette=pimg, dither=Image.Dither.NONE), np.uint8) + 2
    idx = np.where(mask[y0:y1, x0:x1], idx, 0).astype(np.uint8)
    return idx, int(anchor[0] - x0), int(anchor[1] - y0)


# Clown colours (sprite3d-clown-colours). GemRB's SetupPaperdollColours rebuilds the whole palette of an
# animation whose avatars.2da PALETTE is 0 from the 7 colour stats: role r (ROLES order) fills entries
# 4 + 12 r .. 15 + 12 r with its pal16.bmp row, lightest first; 0 stays transparent, 1 is the shadow, 2-3 are
# black and 88-255 copies of other ranges, so a clown BAM uses only 0 and 4-87.
CLOWN_BASE, SHADES = 4, 12
LUM_PCT = (1, 99)                       # a role's luminance percentiles mapped to its lightest/darkest shade


def lum(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def role_map(ida, mask, role_rgb):
    """Role pass RGBA -> role index per pixel (nearest ID colour); lit pixels the role pass left transparent
    (silhouette differences at the edge) take a neighbour's role."""
    ref = np.asarray(role_rgb, np.float32)
    d = ((ida[..., None, :3].astype(np.float32) - ref) ** 2).sum(-1)
    role = d.argmin(-1).astype(np.int16)
    role[ida[..., 3] < ALPHA_MIN] = -1
    for _ in range(8):
        hole = mask & (role < 0)
        if not hole.any():
            break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = np.roll(role, (dy, dx), (0, 1))
            fill = hole & (nb >= 0)
            role[fill] = nb[fill]
            hole &= ~fill
    role[mask & (role < 0)] = ROLE_FALLBACK
    return role


ROLE_FALLBACK = 3                       # skin, for any lit pixel no role reached


def clown(info, imgs, ids):
    """-> (pal, {key: full-size index array}): each pixel in its role's range, shaded by its lit luminance
    stretched over that role's percentiles across every frame."""
    roles = info['roles']
    rmaps = {k: role_map(ids[k], a[..., 3] >= ALPHA_MIN, info['role_rgb']) for k, a in imgs.items()}
    lums = {k: lum(a[..., :3].astype(np.float32)) for k, a in imgs.items()}
    pal = [(0, 255, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)]
    span = {}
    for r in range(len(roles)):
        vals = np.concatenate([lums[k][rmaps[k] == r] for k in imgs])
        if vals.size:
            lo, hi = np.percentile(vals, LUM_PCT)
            span[r] = (float(lo), max(float(hi), float(lo) + 1))
            base = np.concatenate([imgs[k][..., :3][rmaps[k] == r] for k in imgs]).mean(0)
        else:
            base = np.array([128.0, 128.0, 128.0])
        # a preview ramp in the role's own mean colour (the engine replaces it), lightest first
        for j in range(SHADES):
            pal.append(tuple(int(v) for v in np.clip(base * (1.6 - 1.2 * j / (SHADES - 1)), 0, 255)))
    pal += [(0, 0, 0)] * (256 - len(pal))
    out = {}
    for k in imgs:
        idx = np.zeros(lums[k].shape, np.uint8)
        for r, (lo, hi) in span.items():
            sel = rmaps[k] == r
            shade = np.clip(np.floor((hi - lums[k][sel]) / (hi - lo) * SHADES), 0, SHADES - 1)
            idx[sel] = CLOWN_BASE + SHADES * r + shade.astype(np.uint8)
        out[k] = idx
    return pal, out


def build(frames_dir, out_dir, prefix, free=False):
    info, imgs = load(frames_dir)
    if 'roles' in info and not free:
        ids = load(frames_dir, '_id')[1]
        pal, idxs = clown(info, imgs, ids)
        kind = 'clown colours'
    else:
        pal, pimg = palette(imgs)
        idxs = None
        kind = 'free palette'
    frames, seen, fid = [], {}, {}
    for key, a in imgs.items():
        f = to_frame(a, idxs[key] if idxs else pimg, info['anchor'])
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
        if seq not in info['seqs']:
            seq, order = FALLBACK[seq]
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
    print(f'{len(written)} BAMs in {out_dir}: {len(frames)} distinct frames, tallest {h} px, prefix {prefix}, {kind}')


def bam_names(prefix):
    """The BAM resrefs (upper case) a TYPE 9 animation with this prefix loads (check_anims.stance_bams)."""
    return sorted({(prefix + suffix + e).upper() for suffix in STANCES for e in ('', 'E')})


def read_table(path=TABLE):
    """gemrb/sprite3d.json -> [{'anim': int, 'prefix': str, 'space': int, 'palette': int, 'for': str}]."""
    return [{'anim': int(e['anim'], 0), 'prefix': e['prefix'].upper(), 'space': e.get('space', 1),
             'palette': e.get('palette', 1), 'for': e.get('for', '')}
            for e in json.load(open(path, encoding='utf-8'))['anims']]


def avatar_row(e):
    p = e['prefix']
    return (f"0x{e['anim']:04x}     {p:<10} {p:<10} {p:<10} {p:<10} 9          "
            f"{e['space']:<10} {e['palette']:<10} *")


def add_to_game(ovr, bam_dir=None, table=TABLE, log=print):
    """Copy the BAMs of every table entry that has all of them in bam_dir into ovr and add (or replace) its
    avatars.2da row there. -> the entries added."""
    bam_dir = bam_dir or paths.SPRITE3D
    have = ({n.upper()[:-4]: n for n in os.listdir(bam_dir) if n.upper().endswith('.BAM')}
            if os.path.isdir(bam_dir) else {})
    added = []
    for e in read_table(table):
        want = bam_names(e['prefix'])
        miss = [n for n in want if n not in have]
        if miss:
            if len(miss) < len(want):           # a partial set is a broken render, not a build without one
                log(f"  sprite3d: WARNING 0x{e['anim']:04x} {e['prefix']} skipped, missing {' '.join(miss)}")
            continue
        for n in want:
            shutil.copy2(os.path.join(bam_dir, have[n]), os.path.join(ovr, n + '.BAM'))
        added.append(e)
    if added:
        path = os.path.join(ovr, 'avatars.2da')
        keys = {f"0x{e['anim']:04x}" for e in added}
        lines = open(path, encoding='latin-1').read().rstrip('\n').split('\n')
        lines = [l for l in lines if (l.split()[:1] or [''])[0].lower() not in keys]
        lines += [avatar_row(e) for e in added]
        open(path, 'w', encoding='latin-1', newline='\n').write('\n'.join(lines) + '\n')
        log('  sprite3d: rendered animations ' + ', '.join(f"0x{e['anim']:04x} {e['prefix']}" for e in added)
            + f' (TYPE 9, from {bam_dir})')
    return added


def sheet(frames_dir, out_png, dirs=(0, 1, 2, 4)):
    """Contact sheet of the rendered frames, to show the motion: one row per sequence and direction, one
    column per frame, on a stone-grey ground, the sequence name at the row start."""
    from PIL import ImageDraw
    info = json.load(open(os.path.join(frames_dir, 'frames.json'), encoding='utf-8'))
    size, label = info['size'], 90
    cols = max(info['seqs'].values())
    rows = [(seq, d) for seq in info['seqs'] for d in dirs]
    out = Image.new('RGB', (label + cols * size, len(rows) * size), (70, 66, 60))
    draw = ImageDraw.Draw(out)
    for r, (seq, d) in enumerate(rows):
        draw.text((4, r * size + size // 2), f'{seq} d{d}', fill=(255, 255, 255))
        for k in range(info['seqs'][seq]):
            im = Image.open(os.path.join(frames_dir, f'{seq}_d{d}_{k:02d}.png')).convert('RGBA')
            out.paste(im, (label + k * size, r * size), im)
    out.save(out_png)
    print('SHEET', out_png, out.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['bam', 'install', 'sheet'])
    ap.add_argument('src', nargs='?')
    ap.add_argument('dst', nargs='?')
    ap.add_argument('--prefix', default='D3HM')
    ap.add_argument('--free-palette', action='store_true', help='one quantized palette, no clown colours')
    a = ap.parse_args()
    if a.cmd == 'bam':
        if not (a.src and a.dst):
            ap.error('bam needs <frames dir> <out dir>')
        build(a.src, a.dst, a.prefix.upper(), a.free_palette)
    elif a.cmd == 'sheet':
        if not (a.src and a.dst):
            ap.error('sheet needs <frames dir> <out png>')
        sheet(a.src, a.dst)
    else:
        add_to_game(a.dst or paths.OVR, a.src)


if __name__ == '__main__':
    main()
