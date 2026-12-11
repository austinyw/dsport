"""Rendered sprite frames (tools/blender/render_sprites.py) -> GemRB creature animation BAMs, avatars.2da TYPE 6.

usage: sprite3d.py bam <frames dir> <out dir> [--prefix D3HM] [--size H] [--free-palette]
       sprite3d.py install [<bam dir> [<game override dir>]]   (defaults: paths.SPRITE3D, paths.OVR)
       sprite3d.py sheet <frames dir> <out png>   (contact sheet: a row per sequence and direction 0, 1, 2, 4)

bam: one shared 256-colour palette. With a role pass in the frames (frames.json "roles", <frame>_id.png) it is
the IE clown-colour layout (see CLOWN_BASE): every pixel goes to its material role's 12-shade range by its lit
luminance, so GemRB recolours the figure from the CRE's colour stats (sprite3d.json "palette": 0). Without one,
or with --free-palette: 0 transparent, 1 shadow, the rest quantized from every frame ("palette": 1). Each frame
cropped to its opaque pixels with the feet (frames.json "anchor") as the BAM centre, identical frames stored once,
and one BAM per IE_ANI_TWENTYTWO stance file (CharAnimations::AddMHRSuffix, table STANCES; see the
asset-creation reference): <prefix><suffix>.BAM for orientations 0-9 and <prefix><suffix>E.BAM for 10-15, each
stance a block of 8 direction cycles (FALLBACK for older renders); HIDE loads the bare prefix (and <prefix>E),
written as the stand cycle. TYPE 6 draws the equipped weapon, shield and helmet as overlays: each rendered gear
item (frames in <frames dir>/gear/<name>/, the body held out) becomes WP<size><ITM animation code><suffix>[E]
with the same cycles (table GEAR; sprite3d-equipment-overlays).
Which animation ids use which rendered prefix is the table gemrb/sprite3d.json. build_game.py calls add_to_game()
after writing avatars.2da: for every table entry whose BAMs are all in the BAM dir (paths.SPRITE3D) it copies
them and its size's gear overlays into override and adds the TYPE 6 avatars.2da row; an entry without BAMs is
skipped, so the DS sprites stay.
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
# IE_ANI_TWENTYTWO (TYPE 6, CharAnimations::AddMHRSuffix): file suffix -> [(first cycle, rendered sequence,
# frame order 'fwd' / 'rev' / 'last')]; cycle = first + orient / 2, <name>E holds orientations 10-15 (both files
# get all 8 directions). G1: walk, ready, stand (AWAKE), two-weapon ready, head turn, damage, die (also GET_UP),
# twitch, sleep. Attacks by weapon type (1H, 2H, two weapons): slash A1 A2 A7, backslash A3 A4 A8, jab A5 A6 A9;
# the 2H ones (A2 A4 A6) are the two-handed sequences, both hands on the haft (render_sprites.py TWO_HANDED);
# shoot: SA bow, SX crossbow (a sling uses A1). CA: cast (looping), then conjure. HIDE: the bare prefix.
STANCES = {
    'G1': [(0, 'walk', 'fwd'), (8, 'stand', 'fwd'), (16, 'stand', 'fwd'), (24, 'stand', 'fwd'),
           (32, 'headturn', 'fwd'), (40, 'hit', 'fwd'), (48, 'die', 'fwd'), (56, 'twitch', 'fwd'),
           (64, 'sleep', 'fwd')],
    **{s: [(0, 'attack', 'fwd')] for s in ('A1', 'A3', 'A7', 'A8')},
    **{s: [(0, 'jab', 'fwd')] for s in ('A5', 'A9')},
    'A2': [(0, 'attack2h', 'fwd')], 'A4': [(0, 'attack2h', 'fwd')], 'A6': [(0, 'jab2h', 'fwd')],
    'SA': [(0, 'shoot', 'fwd')], 'SX': [(0, 'shoot', 'fwd')],
    'CA': [(0, 'cast', 'fwd'), (8, 'conjure', 'fwd')],
    '': [(0, 'stand', 'fwd')],
}
ANIM_TYPE = 6
# rendered gear item (render_sprites.py GEAR) -> ITM animation code (0x22, tools/items.py ANIM_CODE); GemRB loads
# its overlay as WP<size><code><suffix>[E] (GetMHREquipmentRef; size: the avatars.2da SIZE column), same cycles
GEAR = {'sword': 'S1', 'shortsword': 'SS', 'dagger': 'DD', 'axe': 'AX', 'mace': 'MC', 'spear': 'SP',
        'halberd': 'HB', 'staff': 'QS', 'bow': 'BW', 'crossbow': 'CB', 'sling': 'SL', 'chatkcha': 'CK',
        'shield': 'D3', 'helmet': 'H1'}
# a render without a stance's own sequence (the pilot's six, or a --seq subset) reuses the nearest one, followed
# until a rendered one (jab2h -> jab -> attack)
FALLBACK = {'headturn': ('stand', 'fwd'), 'jab': ('attack', 'fwd'), 'shoot': ('attack', 'fwd'),
            'attack2h': ('attack', 'fwd'), 'jab2h': ('jab', 'fwd'),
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


def build(frames_dir, out_dir, prefix, size='H', free=False):
    """The body BAMs <prefix><suffix>[E], and for each rendered gear item (frames.json "gear", frames in
    gear/<name>/) its overlay BAMs WP<size><code><suffix>[E]."""
    info = json.load(open(os.path.join(frames_dir, 'frames.json'), encoding='utf-8'))
    write_set(frames_dir, out_dir, prefix, free, 'body')
    for g in info.get('gear', []):
        write_set(os.path.join(frames_dir, 'gear', g), out_dir, f'WP{size}{GEAR[g]}', free, g, hide=False)


def write_set(frames_dir, out_dir, prefix, free, label, hide=True):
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
    for suffix, parts in STANCES.items():
        if not (suffix or hide):
            continue
        seqcycles = []
        for base, seq, order in parts:
            while seq not in info['seqs']:
                seq, order = FALLBACK[seq]
            n = info['seqs'][seq]
            ks = {'fwd': list(range(n)), 'rev': list(range(n - 1, -1, -1)), 'last': [n - 1]}[order]
            seqcycles += [[fid[seq, d, k] for k in ks] for d in range(DIRS)]
        # only the frames this file uses, renumbered
        used = sorted({g for c in seqcycles for g in c})
        remap = {g: i for i, g in enumerate(used)}
        cycles = [[remap[g] for g in c] for c in seqcycles]
        data = F.write_bam([frames[g] for g in used], cycles, pal)
        for name in (prefix + suffix, prefix + suffix + 'E'):
            with open(os.path.join(out_dir, name + '.BAM'), 'wb') as f:
                f.write(data)
            written.append(name)
    h = max(fr[0].shape[0] for fr in frames)
    print(f'{label}: {len(written)} BAMs in {out_dir}: {len(frames)} distinct frames, tallest {h} px, '
          f'prefix {prefix}, {kind}')


def bam_names(prefix):
    """The BAM resrefs (upper case) a TYPE 6 animation with this prefix loads for its body
    (check_anims.stance_bams with every weapon type)."""
    return sorted({(prefix + suffix + e).upper() for suffix in STANCES for e in ('', 'E')})


def gear_names(size, code):
    """The overlay BAM resrefs of one ITM animation code (no HIDE file)."""
    return sorted({f'WP{size}{code}{suffix}{e}'.upper() for suffix in STANCES if suffix for e in ('', 'E')})


def read_table(path=TABLE):
    """gemrb/sprite3d.json -> [{'anim': int, 'prefix': str, 'size': str, 'space': int, 'palette': int, 'for': str}]."""
    return [{'anim': int(e['anim'], 0), 'prefix': e['prefix'].upper(), 'size': e.get('size', 'H').upper(),
             'space': e.get('space', 1), 'palette': e.get('palette', 1), 'for': e.get('for', ''),
             'pc': e.get('pc')}
            for e in json.load(open(path, encoding='utf-8'))['anims']]


# PC figures (sprite3d-thrikreen-party-figure): an entry with "pc": {"race": <DS1 exe race index, rules.pc_figure>,
# "colours": {role: pal16 row}} replaces that race's DS1 party figure (rules.pc_anim_id, both sexes) for the PCs
# when the build adds it, and only then: races.2da / racetext.2da ANIM_M / ANIM_F (chargen), the pregens
# (pregens.compile figures=) and PCFIGCOL.2DA, the colour stats chargen and the pregens give that figure (a
# rendered figure is recoloured from the CRE's colour stats: the thri-kreen chitin is the skin role).
# CRE V1.0 colour bytes (IESDP): 0x2C metal ... 0x32 hair
COLOUR_OFF = {'metal': 0x2C, 'minor': 0x2D, 'major': 0x2E, 'skin': 0x2F, 'leather': 0x30, 'armor': 0x31, 'hair': 0x32}
PCFIGCOL = 'PCFIGCOL.2DA'


def pc_figures(added):
    """The rendered entries added to the game that replace a DS1 party figure -> {DS figure anim id: entry}."""
    import rules
    return {rules.pc_anim_id(e['pc']['race'], female): e for e in added if e.get('pc') for female in (False, True)}


def set_pc_figure(cre, figures):
    """Point a PC CRE (bytearray) at its rendered figure, with that figure's colours, if figures has one."""
    e = figures.get(int.from_bytes(cre[0x28:0x2C], 'little'))
    if e:
        cre[0x28:0x2C] = e['anim'].to_bytes(4, 'little')
        for role, row in e['pc'].get('colours', {}).items():
            cre[COLOUR_OFF[role]] = row


def apply_pc_figures(ovr, added, log=print):
    """Rewrite the chargen tables in ovr for the added PC figures and write PCFIGCOL.2DA (always, so chargen can
    load it: a row per rendered PC figure, else one row 0 of -1s). -> pc_figures(added)."""
    figures = pc_figures(added)
    for name in ('RACES.2DA', 'RACETEXT.2DA'):
        path = os.path.join(ovr, name)
        if not figures or not os.path.exists(path):
            continue
        lines = open(path, encoding='latin-1').read().rstrip('\n').split('\n')
        cols = lines[2].split()
        idx = [cols.index(c) + 1 for c in ('ANIM_M', 'ANIM_F')]     # + 1: the row name
        for k in range(3, len(lines)):
            f = lines[k].split()
            for i in idx:
                if i < len(f) and f[i].lstrip('-').isdigit() and int(f[i]) in figures:
                    f[i] = str(figures[int(f[i])]['anim'])
            lines[k] = ' '.join(f)
        open(path, 'w', encoding='latin-1', newline='\n').write('\n'.join(lines) + '\n')
    roles = list(COLOUR_OFF)
    rows = [(e['anim'], [e['pc'].get('colours', {}).get(r, -1) for r in roles])
            for e in {id(e): e for e in figures.values()}.values()] or [(0, [-1] * len(roles))]
    out = ['2DA V1.0', '-1', '       ' + ' '.join(r.upper() for r in roles)]
    out += [f'{anim:<6} ' + ' '.join(str(v) for v in vals) for anim, vals in rows]
    open(os.path.join(ovr, PCFIGCOL), 'w', encoding='latin-1', newline='\n').write('\n'.join(out) + '\n')
    if figures:
        log('  sprite3d: PC figures ' + ', '.join(f'0x{a:04x} -> 0x{e["anim"]:04x} {e["prefix"]}'
                                                  for a, e in figures.items()))
    return figures


def avatar_row(e):
    p = e['prefix']
    return (f"0x{e['anim']:04x}     {p:<10} {p:<10} {p:<10} {p:<10} {ANIM_TYPE:<10} "
            f"{e['space']:<10} {e['palette']:<10} {e['size']}")


def add_to_game(ovr, bam_dir=None, table=TABLE, log=print):
    """Copy the BAMs of every table entry that has all of them in bam_dir into ovr, with every gear overlay
    of its size there (WP<size>*), and add (or replace) its avatars.2da row. -> the entries added."""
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
        gear = [n for n in have if n.startswith('WP' + e['size'])]
        for n in want + gear:
            shutil.copy2(os.path.join(bam_dir, have[n]), os.path.join(ovr, n + '.BAM'))
        e['gear'] = sorted({n[3:5] for n in gear})
        added.append(e)
    if added:
        path = os.path.join(ovr, 'avatars.2da')
        keys = {f"0x{e['anim']:04x}" for e in added}
        lines = open(path, encoding='latin-1').read().rstrip('\n').split('\n')
        lines = [l for l in lines if (l.split()[:1] or [''])[0].lower() not in keys]
        lines += [avatar_row(e) for e in added]
        open(path, 'w', encoding='latin-1', newline='\n').write('\n'.join(lines) + '\n')
        log('  sprite3d: rendered animations '
            + ', '.join(f"0x{e['anim']:04x} {e['prefix']} gear {' '.join(e['gear']) or 'none'}" for e in added)
            + f' (TYPE {ANIM_TYPE}, from {bam_dir})')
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
    ap.add_argument('--size', default='H', help='the avatars.2da SIZE letter in the gear overlay names')
    ap.add_argument('--free-palette', action='store_true', help='one quantized palette, no clown colours')
    a = ap.parse_args()
    if a.cmd == 'bam':
        if not (a.src and a.dst):
            ap.error('bam needs <frames dir> <out dir>')
        build(a.src, a.dst, a.prefix.upper(), a.size.upper(), a.free_palette)
    elif a.cmd == 'sheet':
        if not (a.src and a.dst):
            ap.error('sheet needs <frames dir> <out png>')
        sheet(a.src, a.dst)
    else:
        add_to_game(a.dst or paths.OVR, a.src)


if __name__ == '__main__':
    main()
