"""Convert a Dark Sun region into a GemRB area: TIS + WED + MOS + SR/HT/LM + ARE.

Scope: background (tiles + DS1 walls + non-actor ETAB objects baked in), search map from GMAP,
flat height map, neutral light map, one default entrance; actors/exits/dialogs are added by the caller.

Search-map values (must match override/terrain.2da of the darksun game type):
  1 = walkable            (GMAP 0x00)
  2 = blocked, see-through (GMAP 0x40)
  3 = walkable, opaque     (GMAP 0x80: overhang)
  0 = blocked + opaque     (GMAP 0xC0)
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from region import Game, Region, W, H, T, GM_BLOCK, GM_LOS
from ie import formats as F

SCALE = 3


def area_name(game_tag: str, rid: int) -> str:
    return f'{game_tag}RG{rid:02X}'          # e.g. D1RG2A (6 chars: GemRB appends SR/HT/LM)


def crop_box(region: Region, pad_tiles=2):
    gm = np.frombuffer(region.gmap, np.uint8).reshape(H, W)
    ys, xs = np.where((gm & GM_BLOCK) == 0)
    x0 = max(0, xs.min() - pad_tiles); x1 = min(W, xs.max() + 1 + pad_tiles)
    y0 = max(0, ys.min() - pad_tiles); y1 = min(H, ys.max() + 1 + pad_tiles)
    return x0 * T, y0 * T, x1 * T, y1 * T          # original-pixel box


def convert(game: Game, rid: int, out: str, tag: str = 'D1', full=False, actor_ids=(), write_are=True):
    r = Region(game, rid)
    name = area_name(tag, rid)
    bg = np.frombuffer(bytes(r.render_indexed(walls=True, objects=True, skip=set(actor_ids))), np.uint8).reshape(H*T, W*T)
    x0, y0, x1, y1 = (0, 0, W*T, H*T) if full else crop_box(r)
    src = bg[y0:y1, x0:x1]
    # scale, then pad to 64-multiples (pad with index of darkest colour)
    big = np.kron(src, np.ones((SCALE, SCALE), np.uint8))
    ph, pw = -(-big.shape[0] // 64) * 64, -(-big.shape[1] // 64) * 64
    dark = int(np.argmin([sum(c) for c in r.pal]))
    canvas = np.full((ph, pw), dark, np.uint8)
    canvas[:big.shape[0], :big.shape[1]] = big
    os.makedirs(out, exist_ok=True)
    w_t, h_t = pw // 64, ph // 64
    wr = lambda ext, data: open(os.path.join(out, name + ext), 'wb').write(data)
    wr('.TIS', F.write_tis(canvas, r.pal))
    wr('.WED', F.write_wed(name, w_t, h_t))
    # minimap at original 1x resolution (map window)
    mini = np.full((ph // SCALE, pw // SCALE), dark, np.uint8)
    mini[:src.shape[0], :src.shape[1]] = src
    wr('.MOS', F.write_mos(mini, r.pal))
    # search map: one cell per 16x12 area px; sample GMAP at cell centre
    sw, sh = w_t * 4, -(-(h_t * 64) // 12)
    gm = np.frombuffer(r.gmap, np.uint8).reshape(H, W)
    sr = np.zeros((sh, sw), np.uint8)
    for cy in range(sh):
        oy = (cy * 12 + 6) // SCALE + y0
        for cx in range(sw):
            ox = (cx * 16 + 8) // SCALE + x0
            if ox >= x1 or oy >= y1:
                continue                                  # padding: blocked
            g = gm[oy // T, ox // T]
            sr[cy, cx] = {0x00: 1, 0x40: 2, 0x80: 3}.get(g & 0xC0, 0)
    grey = [(i, i, i) for i in range(256)]
    wr('SR.BMP', F.write_bmp8(sr, [(0, 0, 0)] * 256))
    wr('HT.BMP', F.write_bmp8(np.full((sh, sw), 128, np.uint8), grey))
    wr('LM.BMP', F.write_bmp8(np.zeros((sh, sw), np.uint8), [(255, 255, 255)] + grey[1:]))
    # ARE: one entrance at the walkable cell nearest the walkable-area centre
    ys, xs = np.where(sr == 1)
    cy, cx = ys.mean(), xs.mean()
    k = int(np.argmin((ys - cy) ** 2 + (xs - cx) ** 2))
    ex, ey = int(xs[k] * 16 + 8), int(ys[k] * 12 + 6)
    a = F.Area(name, pw, ph)
    a.entrances.append(('Entry', ex, ey, 0))
    # placements of actor objects, in area coordinates
    a.placements = [(abs(oid), (x - x0) * SCALE, (y - y0 - z) * SCALE, bool(fl & 0x80))
                    for x, y, z, fl, oid in r.etab
                    if abs(oid) in actor_ids and x0 <= x < x1 and y0 <= y < y1]
    a.region = r
    a.crop = (x0, y0, x1, y1)
    if write_are:
        wr('.ARE', a.build())
    print(f'{name}: {pw}x{ph}px ({w_t}x{h_t} tiles), crop orig {x0},{y0}-{x1},{y1}, entry {ex},{ey}, '
          f'walkable {int((sr == 1).sum())}/{sr.size} cells')
    return name, (ex, ey), a


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('game'); ap.add_argument('region', help='hex id')
    ap.add_argument('-o', required=True); ap.add_argument('--full', action='store_true')
    a = ap.parse_args()
    convert(Game(a.game), int(a.region, 16), a.o, full=a.full)
