"""Rendered sprite frames (tools/blender/render_sprites.py) -> GemRB creature animation BAMs, avatars.2da TYPE 6.

usage: sprite3d.py bam <frames dir> <out dir> [--prefix D3HM] [--size H] [--free-palette]
       sprite3d.py addseq <frames dir> <bam dir> --seq run [--prefix D3TK] [--size K]
       sprite3d.py install [<bam dir> [<game override dir>]]   (defaults: paths.SPRITE3D, paths.OVR)
       sprite3d.py sheet <frames dir> <out png>   (contact sheet: a row per sequence and direction 0, 1, 2, 4)
       sprite3d.py preview <bam dir>[=label][,...] <out png> [--prefix D3TK] [--palette skin=88,...] [--bg2 ...]
                   [--gear WPHS1]
                   (the BAMs decoded and recoloured as GemRB draws them, beside BG2 sprites; 1x and _x3;
                   --gear: that overlay drawn over the body)
       sprite3d.py preview --selftest

bam: one shared 256-colour palette. With a role pass in the frames (frames.json "roles", <frame>_id.png) it is
the IE clown-colour layout (see CLOWN_BASE): every pixel goes to its material role's 12-shade range by its lit
luminance, so GemRB recolours the figure from the CRE's colour stats (sprite3d.json "palette": 0). With a shadow
pass (frames.json "shadow", <frame>_sh.png) the figure's cast shadow is index 1 (shadow_mask), which GemRB draws
black, half transparent with the ini's "Translucent Shadows = 1" (gem-demo.ini, so darksun.ini; else opaque). Without one,
or with --free-palette: 0 transparent, 1 shadow, the rest quantized from every frame ("palette": 1). Each frame
cropped to its opaque and shadow pixels with the feet (frames.json "anchor") as the BAM centre, identical frames stored once,
and one BAM per IE_ANI_TWENTYTWO stance file (CharAnimations::AddMHRSuffix, table STANCES; see the
asset-creation reference): <prefix><suffix>.BAM for orientations 0-9 and <prefix><suffix>E.BAM for 10-15, each
stance a block of 8 direction cycles (FALLBACK for older renders); HIDE loads the bare prefix (and <prefix>E),
written as the stand cycle. TYPE 6 draws the equipped weapon, shield and helmet as overlays: each rendered gear
item (frames in <frames dir>/gear/<name>/, the body held out) becomes WP<size><ITM animation code><suffix>[E]
with the same cycles (table GEAR; sprite3d-equipment-overlays).
addseq: a new sequence for figures already called final: only that sequence's G1 cycles in <bam dir>'s BAMs are
replaced (add_sequence); the frames dir holds walk and the new sequence (render_sprites.py --seq walk,run).
Which animation ids use which rendered prefix is the table gemrb/sprite3d.json. build_game.py calls add_to_game()
after writing avatars.2da: for every table entry whose BAMs are all in the BAM dir (paths.SPRITE3D) it copies
them and its size's gear overlays into override and adds the TYPE 6 avatars.2da row; an entry without BAMs is
skipped, so the DS sprites stay. The default BAM dir is art/sprite3d: the figures the user called final, committed
(git ignores art/, so a new file there needs `git add -f`), so no build or player install needs Blender.
Regenerate the thri-kreen (0x7F01) with Blender, then look at it with `sheet` / `preview` before copying it over:
  blender --background --factory-startup --python tools/blender/render_sprites.py -- <frames dir>
          --body sheetkreen --gear weapons          (every other setting at its default)
  sprite3d.py bam <frames dir> art/sprite3d --prefix D3TK --size K
For the slim NPCs (0x7F02) use --body slimkreen and --prefix D3SK --size L instead.
A figure still being worked on stays out of art/sprite3d: `install` it into a built game.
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
# twitch, sleep. The stand is in the ready cycles; stand's own (16) hold the run, the party's jog: STANCE_ROWS
# sends AWAKE to READY and RUN to AWAKE. Attacks by weapon type (1H, 2H, two weapons): slash A1 A2 A7, backslash A3 A4 A8, jab A5 A6 A9;
# the 2H ones (A2 A4 A6) are the two-handed sequences, both hands on the haft (render_sprites.py TWO_HANDED);
# shoot: SA bow, SX crossbow (a sling uses A1). CA: cast (looping), then conjure. HIDE: the bare prefix.
STANCES = {
    'G1': [(0, 'walk', 'fwd'), (8, 'stand', 'fwd'), (16, 'run', 'fwd'), (24, 'stand', 'fwd'),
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
# stances.2da rows (stance, the stance shown instead) of a rendered figure: RUN (15 = HIDE) has no cycle of its own
# in TYPE 6 (AddMHRSuffix: the bare prefix, cycle 0 for every direction), so it takes AWAKE's (1), and AWAKE shows
# READY's (7), the same stand. AWAKE is a looping stance, as a run must be (GetAnimation: the attacks play once).
STANCE_ROWS = ((15, 1), (1, 7))
# rendered gear item (render_sprites.py GEAR) -> ITM animation code (0x22, tools/items.py ANIM_CODE); GemRB loads
# its overlay as WP<size><code><suffix>[E] (GetMHREquipmentRef; size: the avatars.2da SIZE column), same cycles
GEAR = {'sword': 'S1', 'shortsword': 'SS', 'dagger': 'DD', 'axe': 'AX', 'mace': 'MC', 'spear': 'SP',
        'halberd': 'HB', 'staff': 'QS', 'bow': 'BW', 'crossbow': 'CB', 'sling': 'SL', 'chatkcha': 'CK',
        'shield': 'D3', 'helmet': 'H1'}
# a render without a stance's own sequence (the pilot's six, or a --seq subset) reuses the nearest one, followed
# until a rendered one (jab2h -> jab -> attack)
FALLBACK = {'run': ('walk', 'fwd'), 'headturn': ('stand', 'fwd'), 'jab': ('attack', 'fwd'), 'shoot': ('attack', 'fwd'),
            'attack2h': ('attack', 'fwd'), 'jab2h': ('jab', 'fwd'),
            'conjure': ('cast', 'fwd'), 'getup': ('die', 'rev'), 'sleep': ('die', 'last'), 'twitch': ('die', 'last'),
            # a stand/walk/attack review render (kiln_sheet.py, --seq stand,walk,attack): enough BAMs for a preview
            'cast': ('stand', 'fwd'), 'hit': ('stand', 'fwd'), 'die': ('stand', 'last')}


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


SHADOW_LUM = 0.5       # a shadow-pass pixel darker than this share of the lit ground is in the cast shadow


def shadow_mask(sh):
    """Shadow pass RGBA (render_sprites.py <frame>_sh.png: the white ground lit by the key alone, the figure
    unseen) -> bool mask of the figure's cast shadow."""
    ground = sh[..., 3] >= ALPHA_MIN
    if not ground.any():
        return ground
    lit = lum(sh[..., :3].astype(np.float32))
    m = ground & (lit < SHADOW_LUM * np.percentile(lit[ground], 99))
    for _ in range(2):          # a 3x3 majority vote: the penumbra's speckles go, the outline stays a hard edge
        votes = sum(np.roll(m, (dy, dx), (0, 1)).astype(np.int8) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        m = votes >= 5
    return m


def to_frame(a, pimg, anchor, shadow=None):
    """RGBA array -> (indexed crop, cx, cy) or None when fully transparent. pimg: a PIL palette image to
    quantize to (indices + 2), or a full-size index array already computed (clown colours). shadow: a bool mask
    of the cast shadow, drawn as index 1 wherever the figure is not."""
    mask = a[..., 3] >= ALPHA_MIN
    shade = shadow & ~mask if shadow is not None else np.zeros_like(mask)
    if not (mask | shade).any():
        return None
    ys, xs = np.nonzero(mask | shade)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    if isinstance(pimg, np.ndarray):
        idx = pimg[y0:y1, x0:x1]
    else:
        rgb = Image.fromarray(np.ascontiguousarray(a[y0:y1, x0:x1, :3]), 'RGB')
        idx = np.asarray(rgb.quantize(palette=pimg, dither=Image.Dither.NONE), np.uint8) + 2
    idx = np.where(mask[y0:y1, x0:x1], idx, np.where(shade[y0:y1, x0:x1], 1, 0)).astype(np.uint8)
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


def clown(info, imgs, ids, span=None):
    """-> (pal, {key: full-size index array}): each pixel in its role's range, shaded by its lit luminance
    stretched over that role's percentiles across every frame, or over span {role index: (lo, hi)} where it has
    the role."""
    roles = info['roles']
    rmaps = {k: role_map(ids[k], a[..., 3] >= ALPHA_MIN, info['role_rgb']) for k, a in imgs.items()}
    lums = {k: lum(a[..., :3].astype(np.float32)) for k, a in imgs.items()}
    pal = [(0, 255, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)]
    given, span = span or {}, {}
    for r in range(len(roles)):
        vals = np.concatenate([lums[k][rmaps[k] == r] for k in imgs])
        if vals.size:
            lo, hi = np.percentile(vals, LUM_PCT)
            span[r] = given.get(r) or (float(lo), max(float(hi), float(lo) + 1))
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
    shadows = load(frames_dir, '_sh')[1] if info.get('shadow') else {}
    frames, seen, fid = [], {}, {}
    for key, a in imgs.items():
        sh = shadow_mask(shadows[key]) if key in shadows else None
        f = to_frame(a, idxs[key] if idxs else pimg, info['anchor'], sh)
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


REF_SEQ = 'walk'        # the sequence whose shades in the final BAMs tell add_sequence their luminance spans


def g1_base(seq):
    return next(first for first, s, _ in STANCES['G1'] if s == seq)


def full_index(frame, anchor, shape):
    """A BAM frame -> its indices on the render's canvas (0 around it)."""
    a, cx, cy = frame
    out = np.zeros(shape, np.uint8)
    y, x = anchor[1] - cy, anchor[0] - cx
    out[y:y + a.shape[0], x:x + a.shape[1]] = a
    return out


def fit_spans(roles, imgs, ids, info, final):
    """The luminance span of each role in final BAMs, from final {key: index canvas} of frames rendered again
    (imgs, ids): a straight line through luminance over shade, without the two clamped end shades -> {role index: (lo, hi)};
    a role with too few pixels is left out."""
    lums, shades, rs = [], [], []
    for k, f in final.items():
        both = (imgs[k][..., 3] >= ALPHA_MIN) & (f >= CLOWN_BASE)
        rm = role_map(ids[k], imgs[k][..., 3] >= ALPHA_MIN, info['role_rgb'])
        r, sh = np.divmod(f.astype(int) - CLOWN_BASE, SHADES)
        ok = both & (r == rm) & (sh > 0) & (sh < SHADES - 1)
        lums.append(lum(imgs[k][..., :3].astype(np.float32))[ok])
        shades.append(sh[ok])
        rs.append(r[ok])
    lums, shades, rs = map(np.concatenate, (lums, shades, rs))
    span = {}
    for r in range(len(roles)):
        x, y = shades[rs == r], lums[rs == r]
        if x.size < 100 or np.unique(x).size < 3:
            continue
        slope, top = np.polyfit(x + 0.5, y, 1)
        if slope < 0:
            span[r] = (float(top + slope * SHADES), float(top))
    return span


def add_sequence(frames_dir, bam_dir, prefix, size, seq):
    """Put a newly rendered sequence into the G1 BAMs of a final figure and its gear in bam_dir; every other cycle
    keeps its pixels, and the palette stays (one per figure). The shades match the final BAMs': their luminance
    spans came from a full render, so they are read back from REF_SEQ, rendered again beside the new sequence."""
    info = json.load(open(os.path.join(frames_dir, 'frames.json'), encoding='utf-8'))
    sets = [(frames_dir, prefix)] + [(os.path.join(frames_dir, 'gear', g), f'WP{size}{GEAR[g]}')
                                     for g in info.get('gear', [])]
    for src, pre in sets:
        info, imgs = load(src)
        ids = load(src, '_id')[1]
        shadows = load(src, '_sh')[1] if info.get('shadow') else {}
        path = os.path.join(bam_dir, pre + 'G1.BAM')
        frames, cycles, pal, _ = read_bam(open(path, 'rb').read())
        ref = {k: full_index(frames[cycles[g1_base(REF_SEQ) + k[1]][k[2]]], info['anchor'], a.shape[:2])
               for k, a in imgs.items() if k[0] == REF_SEQ}
        span = fit_spans(info['roles'], imgs, ids, info, ref)
        idxs = clown(info, imgs, ids, span)[1]
        near = [np.abs(idxs[k].astype(int) - f)[(f >= CLOWN_BASE) & (imgs[k][..., 3] >= ALPHA_MIN)] for k, f in ref.items()]
        near = np.concatenate(near)
        base, n = g1_base(seq), info['seqs'][seq]
        pool, cyc = [], []
        for c, old in enumerate(cycles):
            if base <= c < base + DIRS:
                new = [to_frame(imgs[seq, c - base, k], idxs[seq, c - base, k], info['anchor'],
                                shadow_mask(shadows[seq, c - base, k]) if shadows else None)
                       or (np.zeros((1, 1), np.uint8), 0, 0) for k in range(n)]
            else:
                new = [frames[g] for g in old]
            cyc.append([])
            for f in new:
                sig = (f[0].tobytes(), f[0].shape, f[1], f[2])
                hit = next((i for i, (s, _) in enumerate(pool) if s == sig), None)
                if hit is None:
                    hit = len(pool)
                    pool.append((sig, f))
                cyc[-1].append(hit)
        data = F.write_bam([f for _, f in pool], cyc, [tuple(c) for c in pal])
        f2, c2, pal2, _ = read_bam(data)
        for c, old in enumerate(cycles):              # the final cycles must come through unchanged
            if not base <= c < base + DIRS:
                assert all(np.array_equal(frames[i][0], f2[j][0]) and frames[i][1:] == f2[j][1:]
                           for i, j in zip(old, c2[c], strict=True)), (pre, c)
        assert [tuple(c) for c in pal2] == [tuple(c) for c in pal], pre
        for e in ('', 'E'):
            open(os.path.join(bam_dir, f'{pre}G1{e}.BAM'), 'wb').write(data)
        print(f'{pre}: {seq} in G1 cycles {base}-{base + DIRS - 1}, {n} frames; {REF_SEQ} rendered again: '
              f'{(near <= 1).mean():.1%} of its pixels within one shade of the final BAM')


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
             'pc': e.get('pc'), 'npc': e.get('npc')}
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
    for name in ('races.2da', 'racetext.2da'):     # as build_game writes them (Linux: case matters)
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


def apply_npc_figure(ovr, entry):
    """Stage B has copied the CREs. A partial build can lack some of the NPCs."""
    npc = entry['npc']
    for oid in npc['oids']:
        path = os.path.join(ovr, f'D1C{oid:05d}.CRE')
        if not os.path.isfile(path):
            continue
        with open(path, 'r+b') as f:
            f.seek(0x28)
            f.write(entry['anim'].to_bytes(4, 'little'))
            for role, row in npc.get('colours', {}).items():
                f.seek(COLOUR_OFF[role])
                f.write(bytes([row]))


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
    # Layout.ovr is <game>/override. NPC object numbers are local to that game.
    game = os.path.basename(os.path.dirname(os.path.abspath(ovr))).lower()
    for e in read_table(table):
        if e['npc'] and e['npc']['game'] != game:
            continue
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
        if e['npc']:
            apply_npc_figure(ovr, e)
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


# Game-view preview (sprite3d-game-view-preview): the written BAMs decoded back and coloured as GemRB draws them,
# so look decisions are judged on what the player sees (ALPHA_MIN's hard edge, 12-shade role ramps, no alpha).
PAL16 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gemrb', 'override', 'pal16.png')
# (label, BAM suffix, first cycle, render direction, frame: 'first' / 'mid'); cycle = first + direction
PREVIEW = [('stand S', 'G1', 8, 0, 'first'), ('stand W', 'G1', 8, 2, 'first'), ('stand N', 'G1', 8, 4, 'first'),
           ('walk S', 'G1', 0, 0, 'mid'), ('run W', 'G1', 16, 2, 'mid'), ('attack S', 'A1', 0, 0, 'mid')]
BG2_DIR = 'E:/games/Baldurs Gate 2'
# BG2 reference sprites, read at run time (never copied): BAM:cycle[@CRE whose colour stats recolour it with BG2's
# MPALETTE]. CHMF4G1 cycle 9: human fighter (plate) standing south, in Minsc's colours; MTROG1 9: a troll.
BG2_REFS = ['CHMF4G1:9@MINSC7', 'CHMB1G1:9@ANOMEN7', 'MTROG1:9']
# a typical PC's colour stats: Kitik's (pregen DSPG14, party 1's thri-kreen, as the build writes it); the table
# entry's pc colours go on top, as set_pc_figure does, so every role is set and the palette is the engine's
TYPICAL_PC = {'metal': 2, 'minor': 4, 'major': 5, 'skin': 0, 'leather': 3, 'armor': 1, 'hair': 1}
GROUND = (112, 92, 66)                 # a DS1 sand-ground mid tone behind the figures
SHADOW = (0, 0, 0, 128)                 # BAM index 1, drawn half-transparent black


def read_bam(data):
    from ui_art import read_bam as rb
    return rb(data)


def recolour(pal, rows, colours):
    """A clown palette (256 rgb) with role ranges 4 + 12 r replaced by gradient rows (lightest first) chosen by
    colours {role: row}; roles not given keep the BAM's own ramp (GemRB: the CRE's colour stats)."""
    pal = list(pal)
    for role, row in colours.items():
        r = list(COLOUR_OFF).index(role)
        for j in range(SHADES):
            pal[CLOWN_BASE + SHADES * r + j] = tuple(int(v) for v in rows[row][j])
    if colours:     # 88-255: 8-colour copies of other ranges, as GemRB's SetupPaperdollColours rebuilds them
        for dst, src in PAPERDOLL_COPIES:
            pal[dst:dst + 8] = pal[src:src + 8]
        pal[1] = (0, 0, 0)
    return pal[:256]


# CharAnimations.cpp SetupPaperdollColours: (first entry, copied from) for 88-255 (minor 0x11, major 0x1d,
# metal 0x05, leather 0x35, skin 0x29)
PAPERDOLL_COPIES = ([(0x58, 0x11), (0x60, 0x1d), (0x68, 0x11), (0x70, 0x05), (0x78, 0x35), (0x80, 0x35),
                     (0x88, 0x11)] + [(i, 0x35) for i in range(0x90, 0xA8, 8)] + [(0xB0, 0x29)]
                    + [(i, 0x35) for i in range(0xB8, 0xFF, 8)])


def to_rgba(frame, pal, key=0):
    """(HxW indices, cx, cy) -> RGBA array as the engine draws it: key transparent, 1 the shadow, rest opaque."""
    idx = frame[0]
    lut = np.array([tuple(c) + (255,) for c in pal], np.uint8)
    lut[key] = (0, 0, 0, 0)
    if key != 1:
        lut[1] = SHADOW
    return lut[idx]


def pal_rows(png):
    a = np.asarray(Image.open(png).convert('RGB'))
    return [a[y] for y in range(a.shape[0])]


def over(a, cx, cy, b, bx, by):
    """Two RGBA tiles with their anchors -> (b drawn over a, cx, cy) on a canvas holding both."""
    left, up = max(cx, bx), max(cy, by)
    w = left + max(a.shape[1] - cx, b.shape[1] - bx)
    h = up + max(a.shape[0] - cy, b.shape[0] - by)
    out = Image.new('RGBA', (w, h))
    for t, tx, ty in ((a, cx, cy), (b, bx, by)):
        out.alpha_composite(Image.fromarray(t, 'RGBA'), (left - tx, up - ty))
    return np.asarray(out), left, up


def preview_tiles(bam_dir, prefix, colours, gear=None):
    """gear: an overlay resref prefix (WP<size><code>, e.g. WPHS1) drawn over the body as GemRB does."""
    rows = pal_rows(PAL16)
    out = []
    for label, suffix, first, d, which in PREVIEW:
        tile = None
        for p in [prefix] + ([gear] if gear else []):
            path = os.path.join(bam_dir, p + suffix + '.BAM')
            if p == gear and not os.path.exists(path):
                continue
            frames, cycles, pal, key = read_bam(open(path, 'rb').read())
            c = cycles[first + d]
            f = frames[c[0] if which == 'first' else c[len(c) // 2]]
            t = (to_rgba(f, recolour(pal, rows, colours), key), f[1], f[2])
            tile = t if tile is None else over(*tile, *t)
        out.append((label, *tile))
    return out


def bg2_tiles(refs, gamedir=BG2_DIR):
    """BG2 sprites as the engine draws them: [(label, rgba, cx, cy)]; [] without the install."""
    if not os.path.isdir(gamedir):
        print('preview: no BG2 at', gamedir, '- reference sprites left out')
        return []
    import io
    import ie_area_export as E
    g = E.Game(gamedir)
    rows = pal_rows(io.BytesIO(g.get('MPALETTE', E.T_BMP)))
    out = []
    for spec in refs:
        res, _, cre = spec.partition('@')
        name, _, cyc = res.partition(':')
        frames, cycles, pal, key = read_bam(g.get(name, 0x3E8))
        f = frames[cycles[int(cyc or 0)][0]]
        colours = {}
        if cre:
            b = g.get(cre, 0x3F1)
            colours = {r: b[o] for r, o in COLOUR_OFF.items()}
        out.append(('BG2 ' + name, to_rgba(f, recolour(pal, rows, colours), key), f[1], f[2]))
    return out


def compose(rows, pad=6, label_h=12):
    """rows: [(row label, [(tile label, rgba, cx, cy)])] -> RGB sheet, every figure's feet on its row's baseline."""
    from PIL import ImageDraw
    tiles = [t for _, ts in rows for t in ts]
    up = max(cy for *_, cy in tiles)
    down = max(a.shape[0] - cy for _, a, _, cy in tiles)
    left = max(cx for _, _, cx, _ in tiles)
    right = max(a.shape[1] - cx for _, a, cx, _ in tiles)
    tw, th = left + right + pad, up + down + pad + label_h
    head = 80
    cols = max(len(ts) for _, ts in rows)
    out = Image.new('RGB', (head + cols * tw, len(rows) * th), GROUND)
    draw = ImageDraw.Draw(out)
    for r, (name, ts) in enumerate(rows):
        draw.text((2, r * th + th // 2), name, fill=(255, 255, 255))
        for k, (lab, a, cx, cy) in enumerate(ts):
            x0, y0 = head + k * tw, r * th
            draw.text((x0 + 2, y0 + 1), lab, fill=(230, 230, 210))
            im = Image.fromarray(a, 'RGBA')
            out.paste(im, (x0 + pad // 2 + left - cx, y0 + label_h + pad // 2 + up - cy), im)
    return out


def preview(bam_dirs, out_png, prefix='D3TK', colours=None, refs=BG2_REFS, gear=None):
    """Sheets of the figure(s) as the game draws them, 1x and 3x (<out>_x3.png): a row per BAM dir ('dir=label'),
    then the BG2 reference sprites at the same zoom. colours: {role: pal16 row} over TYPICAL_PC, default the table
    entry's pc colours."""
    if colours is None:
        colours = next((e['pc'].get('colours', {}) for e in read_table() if e['prefix'] == prefix and e.get('pc')), {})
    colours = {**TYPICAL_PC, **colours}
    rows = []
    for spec in bam_dirs:
        d, _, name = spec.partition('=')
        rows.append((name or os.path.basename(os.path.normpath(d)), preview_tiles(d, prefix, colours, gear)))
    ref = bg2_tiles(refs) if refs else []
    if ref:
        rows.append(('BG2', ref))
    im = compose(rows)
    im.save(out_png)
    base, ext = os.path.splitext(out_png)
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(base + '_x3' + ext)
    hs = {name: max(cy for _, _, _, cy in ts) for name, ts in rows}
    print('PREVIEW', out_png, im.size, 'colours', colours, 'height above feet', hs)


def preview_selftest():
    """Round trip: a frame with transparent, shadow and every role's pixels -> write_bam -> read_bam gives the
    same indices and anchor; recolour puts the pal16 row on the role's range and to_rgba keeps index 0 clear."""
    rng = np.random.default_rng(1)
    idx = rng.integers(0, 88, (37, 23)).astype(np.uint8)
    pal = [(0, 255, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)] + [(i, i, i) for i in range(4, 256)]
    data = F.write_bam([(idx, 11, 30), (idx[:5, :7].copy(), 2, 4)], [[0, 1], [1]], pal)
    frames, cycles, pal2, key = read_bam(data)
    assert key == 0 and cycles == [[0, 1], [1]], (key, cycles)
    assert np.array_equal(frames[0][0], idx) and frames[0][1:] == (11, 30), frames[0][1:]
    assert np.array_equal(frames[1][0], idx[:5, :7]) and frames[1][1:] == (2, 4)
    assert [tuple(c) for c in pal2[1:]] == pal[1:], 'palette'
    rows = pal_rows(PAL16)
    p = recolour(pal2, rows, {'skin': 88})
    s = CLOWN_BASE + SHADES * list(COLOUR_OFF).index('skin')
    assert [tuple(c) for c in p[s:s + SHADES]] == [tuple(int(v) for v in c) for c in rows[88]], 'skin row'
    assert p[CLOWN_BASE] == pal2[CLOWN_BASE], 'metal kept'
    a = to_rgba(frames[0], p, key)
    assert (a[..., 3][idx == 0] == 0).all() and (a[..., 3][idx == 1] == 128).all() and (a[..., 3][idx > 1] == 255).all()
    print('preview selftest OK: 2 frames, 2 cycles, palette and pixels round-trip')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['bam', 'addseq', 'install', 'sheet', 'preview'])
    ap.add_argument('src', nargs='?')
    ap.add_argument('dst', nargs='?')
    ap.add_argument('--prefix', default='D3HM')
    ap.add_argument('--size', default='H', help='the avatars.2da SIZE letter in the gear overlay names')
    ap.add_argument('--seq', default='run', help='addseq: the new sequence')
    ap.add_argument('--free-palette', action='store_true', help='one quantized palette, no clown colours')
    ap.add_argument('--palette', help='preview: role=pal16 row,... (default: the table entry pc colours)')
    ap.add_argument('--bg2', default=','.join(BG2_REFS), help="preview: BG2 BAM:cycle[@CRE],... ('' for none)")
    ap.add_argument('--gear', help='preview: a gear overlay prefix drawn over the body (WP<size><code>, e.g. WPHS1)')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'preview':
        if a.selftest:
            return preview_selftest()
        if not (a.src and a.dst):
            ap.error('preview needs <bam dir>[=label][,<bam dir>...] <out png>')
        cols = None
        if a.palette is not None:
            cols = {k: int(v) for k, _, v in (p.partition('=') for p in a.palette.split(',') if p)}
        preview(a.src.split(','), a.dst, a.prefix.upper(), cols, [r for r in a.bg2.split(',') if r],
                (a.gear or '').upper() or None)
    elif a.cmd == 'bam':
        if not (a.src and a.dst):
            ap.error('bam needs <frames dir> <out dir>')
        build(a.src, a.dst, a.prefix.upper(), a.size.upper(), a.free_palette)
    elif a.cmd == 'addseq':
        if not (a.src and a.dst):
            ap.error('addseq needs <frames dir> <bam dir>')
        add_sequence(a.src, a.dst, a.prefix.upper(), a.size.upper(), a.seq)
    elif a.cmd == 'sheet':
        if not (a.src and a.dst):
            ap.error('sheet needs <frames dir> <out png>')
        sheet(a.src, a.dst)
    else:
        add_to_game(a.dst or paths.OVR, a.src)


if __name__ == '__main__':
    main()
