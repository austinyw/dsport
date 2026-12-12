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


def main():
    src, out = sys.argv[1], sys.argv[2]
    cliff = opt('--cliff', 64) // STEP                      # cliff face height, in cells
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
