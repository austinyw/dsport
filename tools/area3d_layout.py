"""Read a DS1 area's own art into a 3D layout for tools/blender/area_scene.py (task area3d-pilot).

    python tools/area3d_layout.py work/ds1/merged/areas/D1RG02.png art/area3d/D1RG02 [--cliff 64] [--preview]

The area png (3x, region palette) is read at DS's 1x scale in blocks of STEP px. Every block is classed
by its mean colour: mesa (brown sand, rim and strata), gold sand, lavender salt flat, cactus green and the
dark purple boulders. Mesas are the brown blocks with their enclosed holes filled (grey patches, cacti
and boulders standing on a top); the gold patches and the salt flat are the canyon floor.

DS draws a mesa in its own 3/4 view: the top, then its south cliff face CLIFF px tall below it. So the
mesa's screen mask is its top dilated down by CLIFF, and the top is the mask eroded the same way; the
ground footprint of the mesa (where the 3D block stands) is that top moved down by CLIFF, because the
camera lifts a top CLIFF px up the screen. The scene raises the footprint and renders it from the same
camera, so the top lands where DS drew it and the face fills the band DS drew the strata in.

Writes <out>/layout.npz (all arrays on the STEP px grid of screen rows):
    height  uint8  1 where the ground is raised (the footprint)
    surface uint8  terrain class of the visible surface (index into SURFACES)
and <out>/props.json: [class, x, y, on_top] with x, y the prop's foot in 1x area pixels (screen).

Other areas (task area3d-from-layout) take the generic path, driven by their AREAS profile: raised and
floor terrain classes with reference colours (k-means on the area png), the cliff band in px, the face
material and profile ('cliff' strata or 'wall' plumb brick) written into props.json, hole fill and
smoothing sizes, cacti from green blobs, `sr` (raised only where <area>_sr.png blocks walking, which drops
floor vines and stains), `floor_smooth` and `speck` (floor patches under `speck` cells join the floor
around them). D1RG09 (wilderness) and D1RG28 (city) have profiles; a new area needs one.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

STEP = 4                                   # 1x px per layout cell
SURFACES = ['salt_flat', 'sand_ochre', 'salt_flat', 'sand_gold']   # [2]: salt patches on the mesa tops


def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def box(m, r):
    """Mean of a boolean/float map over a (2r+1) square, edges clamped."""
    m = np.pad(m.astype(np.float32), r, mode='edge')
    c = m.cumsum(0).cumsum(1)
    c = np.pad(c, ((1, 0), (1, 0)))
    k = 2 * r + 1
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def fill_holes(m):
    """Fill the parts of ~m that do not reach the map border (flood fill from the border)."""
    outside = np.zeros_like(m)
    outside[0, :] = ~m[0, :]; outside[-1, :] = ~m[-1, :]; outside[:, 0] = ~m[:, 0]; outside[:, -1] = ~m[:, -1]
    free = ~m
    while True:
        grown = outside.copy()
        grown[1:] |= outside[:-1]; grown[:-1] |= outside[1:]; grown[:, 1:] |= outside[:, :-1]; grown[:, :-1] |= outside[:, 1:]
        grown &= free
        if (grown == outside).all():
            return ~outside
        outside = grown


def blobs(mask, min_cells):
    """Connected 4-neighbour groups of True cells: list of (cells ys, xs)."""
    seen = np.zeros_like(mask)
    out = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        stack, cells = [(y0, x0)], []
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop(); cells.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True; stack.append((yy, xx))
        if len(cells) >= min_cells:
            out.append(np.array(cells))
    return out


def cells_of(src):
    """The area png at 1x, in STEP px cells: (cell mean colours (gh, gw, 3), per-pixel blocks, 1x size)."""
    img = Image.open(src).convert('RGB')
    w1, h1 = img.width // 3, img.height // 3
    rgb = np.asarray(img.resize((w1, h1), Image.NEAREST), np.float32)
    gh, gw = h1 // STEP, w1 // STEP
    px = rgb[:gh * STEP, :gw * STEP].reshape(gh, STEP, gw, STEP, 3)
    return px.mean((1, 3)), px, (w1, h1)


def is_green(px):
    pr, pg, pb = px[..., 0], px[..., 1], px[..., 2]
    return ((pg > pr + 10) & (pg > pb)).mean((1, 3)) > 0.3


def top_and_footprint(raised, cliff):
    """DS's 3/4 view: top = the raised mask eroded from below by the face band (`cliff` cells), the footprint
    = that top moved down by the band. Below the map's bottom edge the raised ground goes on."""
    gh = raised.shape[0]
    ext = np.vstack([raised, np.repeat(raised[-1:], cliff, 0)])
    top = raised.copy()
    for k in range(1, cliff + 1):
        top &= ext[k:k + gh]
    height = np.zeros_like(top)
    height[cliff:] = top[:-cliff]
    return top, height


def write(out, height, surface, surfaces, props, cliff, size, extra=None):
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(os.path.join(out, 'layout.npz'), height=height.astype(np.uint8), surface=surface,
                        step=np.array(STEP), cliff=np.array(cliff * STEP), size=np.array(size))
    with open(os.path.join(out, 'props.json'), 'w', newline='\n') as f:
        json.dump({'surfaces': surfaces, 'props': props, **(extra or {})}, f, indent=0)
    print(f'layout {height.shape[1]}x{height.shape[0]} cells, raised {height.mean():.1%}, props {len(props)}')


# Per-area profiles for the generic path (task area3d-from-layout). Each cell takes the class of the nearest
# reference colour (cell means at 1x, measured 2026-12-17 by k-means on the area png); `raised` classes are
# the ground DS drew up high (outcrops, wall tops and the faces below them), `floor` classes the ground.
# cliff: the face band DS draws below a raised top (1x px); face/profile: the kit material and the shape of
# that face in area_scene.py ('cliff': strata and ledges, 'wall': plumb masonry); fill: enclosed floor
# notches below this many cells count as raised (props on a top); smooth: box radius on the raised share.
AREAS = {
    'D1RG09': dict(raised={'rock_mauve': [(101, 70, 78), (72, 37, 47), (131, 96, 106)]},
                   floor={'pale_flats': [(203, 170, 169), (160, 136, 138)]},
                   cliff=64, face='cliff_face', profile='cliff', fill=200, smooth=2, cactus=True),
    'D1RG28': dict(raised={'brick_red': [(132, 48, 21), (112, 40, 17), (161, 62, 32), (116, 58, 45), (75, 36, 17)]},
                   floor={'flagstone_pink': [(193, 140, 121)], 'packed_earth': [(139, 102, 68)]},
                   cliff=32, face='brick_red', profile='wall', fill=40, smooth=1, cactus=False, sr=True,
                   floor_smooth=4, speck=150),
}


def generic(src, out, prof):
    col, px, size = cells_of(src)
    gh, gw = col.shape[:2]
    cliff = prof['cliff'] // STEP
    names = list(prof['raised']) + list(prof['floor'])
    refs = [(i, c) for i, n in enumerate(names) for c in (prof['raised'].get(n) or prof['floor'][n])]
    d = np.stack([((col - np.array(c, np.float32)) ** 2).sum(-1) for _, c in refs])
    cls = np.array([i for i, _ in refs])[d.argmin(0)]
    green = is_green(px)
    n_up = len(prof['raised'])
    r = prof['smooth']
    raised = box((cls < n_up) & ~green, r) > 0.5
    if prof.get('sr'):                                       # only where the search map blocks walking: drops
        sr = Image.open(src[:-4] + '_sr.png')                # the floor's dark vines and stains
        blocked = np.asarray(sr.resize((gw, gh), Image.NEAREST)) == 0
        raised &= box(blocked, 2) > 0
    for cells in blobs(~raised, 1):                         # notches under props on a top: part of the top
        if len(cells) < prof['fill'] and cells[:, 0].max() < gh - 1:
            raised[cells[:, 0], cells[:, 1]] = True
    top, height = top_and_footprint(raised, cliff)
    share = np.stack([box(cls == k, prof.get('floor_smooth', 2)) for k in range(len(names))])
    share[:n_up] = -1
    surface = share.argmax(0).astype(np.uint8)               # the floor class around each cell
    for k in range(n_up, len(names)):                        # specks (floor vines, cracks) join the floor around them
        for cells in blobs((surface == k) & ~raised, 1):
            if len(cells) < prof.get('speck', 0):
                s = share[:, cells[:, 0], cells[:, 1]].copy()
                s[k] = -1
                surface[cells[:, 0], cells[:, 1]] = s.sum(1).argmax()
    surface[raised] = 0 if n_up == 1 else np.stack([box(cls == k, 2) for k in range(n_up)]).argmax(0)[raised]
    props = []
    if prof['cactus']:
        for cells in blobs(green, 3):
            ys, xs = cells[:, 0], cells[:, 1]
            fy, fx = ys.max(), int(round(xs.mean()))
            props.append(['cactus', int(fx * STEP + STEP // 2), int(fy * STEP + STEP), bool(top[fy, fx])])
    write(out, height, surface, names, props, cliff, size, {'face': prof['face'], 'profile': prof['profile']})
    return surface, raised, top, height


def preview(out, surface, mask, top, height, pal):
    pv = np.array(pal, np.uint8)[surface]
    pv[mask & ~top] = (90, 50, 20)                           # the face band DS drew
    pv[height.astype(bool) & ~mask] = (255, 0, 255)          # footprint outside DS's raised ground (should be rare)
    gh, gw = surface.shape
    Image.fromarray(pv).resize((gw * 2, gh * 2), Image.NEAREST).save(os.path.join(out, 'layout_preview.png'))


def main():
    src, out = sys.argv[1], sys.argv[2]
    area = os.path.basename(src).split('.')[0].upper()
    if area in AREAS:
        prof = AREAS[area]
        surface, raised, top, height = generic(src, out, prof)
        if '--preview' in sys.argv:
            pal = [prof['raised'].get(n, prof['floor'].get(n))[0] for n in list(prof['raised']) + list(prof['floor'])]
            preview(out, surface, raised, top, height, pal)
        return
    cliff = opt('--cliff', 64) // STEP                      # cliff face height, in cells (D1RG02, the pilot)
    img = Image.open(src).convert('RGB')
    w1, h1 = img.width // 3, img.height // 3
    rgb = np.asarray(img.resize((w1, h1), Image.NEAREST), np.float32)
    gh, gw = h1 // STEP, w1 // STEP
    rgb = rgb[:gh * STEP, :gw * STEP].reshape(gh, STEP, gw, STEP, 3)
    px = rgb.reshape(gh, STEP, gw, STEP, 3)
    r, g, b = (rgb.mean((1, 3))[..., i] for i in range(3))
    # Per pixel tests, then the share of each block.
    pr, pg, pb = px[..., 0], px[..., 1], px[..., 2]
    green = ((pg > pr + 10) & (pg > pb)).mean((1, 3)) > 0.3
    boulder = ((pb >= pr - 4) & (pg < pr) & (pr + pg + pb < 300)).mean((1, 3)) > 0.6
    gold = (r > 185) & (g > 125) & (r - b > 90)
    brown = (r - b > 45) & ~gold
    brown = box(brown, 2) > 0.5                              # drop specks, close the dither
    mesa = fill_holes(brown | green | boulder) & ~(gold & ~brown)
    mesa = box(mesa, 1) > 0.5
    for cells in blobs(~mesa, 1):                            # notches under tents and props: part of the top
        if len(cells) < 200 and cells[:, 0].max() < gh - 1:
            mesa[cells[:, 0], cells[:, 1]] = True
    # Top = the mask eroded from below by the cliff band; footprint = top moved down by the band.
    # Below the map's bottom edge the mesa goes on (no face is drawn there).
    ext = np.vstack([mesa, np.repeat(mesa[-1:], cliff, 0)])
    top = mesa.copy()
    for k in range(1, cliff + 1):
        top &= ext[k:k + gh]
    height = np.zeros_like(top)
    height[cliff:] = top[:-cliff]
    surface = np.zeros((gh, gw), np.uint8)                   # salt flat
    pale = box((r - b < 25) & (r > 140), 3) > 0.5
    surface[gold] = SURFACES.index('sand_gold')
    surface[mesa] = SURFACES.index('sand_ochre')
    surface[mesa & pale & ~brown] = 2
    props = []
    for kind, m, n in (('cactus', green, 3), ('boulder', boulder, 10)):
        for cells in blobs(m, n):
            ys, xs = cells[:, 0], cells[:, 1]
            fy, fx = ys.max(), int(round(xs.mean()))
            props.append([kind, int(fx * STEP + STEP // 2), int(fy * STEP + STEP), bool(top[fy, fx])])
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(os.path.join(out, 'layout.npz'), height=height.astype(np.uint8), surface=surface,
                        step=np.array(STEP), cliff=np.array(cliff * STEP), size=np.array([w1, h1]))
    with open(os.path.join(out, 'props.json'), 'w', newline='\n') as f:
        json.dump({'surfaces': SURFACES, 'props': props}, f, indent=0)
    print(f'layout {gw}x{gh} cells, raised {height.mean():.1%}, props {len(props)}')
    if '--preview' in sys.argv:
        pal = np.array([(156, 128, 150), (150, 90, 44), (200, 190, 200), (220, 160, 80)], np.uint8)
        pv = pal[surface]
        pv[mesa & ~top] = (90, 50, 20)                       # the cliff band DS drew
        pv[height.astype(bool) & ~mesa] = (255, 0, 255)      # footprint outside DS's mesa (should be rare)
        im = Image.fromarray(pv).resize((gw * 2, gh * 2), Image.NEAREST)
        im.save(os.path.join(out, 'layout_preview.png'))


if __name__ == '__main__':
    main()
