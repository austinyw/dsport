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
from plain.areasrc import write_art
import doors as D

SCALE = 3


def area_name(game_tag: str, rid: int) -> str:
    return f'{game_tag}RG{rid:02X}'          # e.g. D1RG2A (6 chars: GemRB appends SR/HT/LM)


def crop_box(region: Region, pad_tiles=2):
    gm = np.frombuffer(region.gmap, np.uint8).reshape(H, W)
    ys, xs = np.where((gm & GM_BLOCK) == 0)
    x0 = max(0, xs.min() - pad_tiles); x1 = min(W, xs.max() + 1 + pad_tiles)
    y0 = max(0, ys.min() - pad_tiles); y1 = min(H, ys.max() + 1 + pad_tiles)
    return x0 * T, y0 * T, x1 * T, y1 * T          # original-pixel box


def pickup_ids(gpldata, rid):
    """Object ids the region's MAS script registers PICKUP handlers for (CREATE_PICKUP_TRIGGER)."""
    import re, gpl
    if rid not in gpldata.types.get('MAS ', {}):
        return set()
    return {int(m) for ins in gpl.disasm(gpldata, 'MAS ', rid) if ins['op'] == 'CREATE_PICKUP_TRIGGER'
            for m in re.findall(r'name\(-(\d+)', ins['args'])}


def pile_name(oid: int, k: int) -> str:
    return f'PK{oid}_{k}'                  # ARE container (ground pile) of the k-th placement of item `oid`


def add_piles(a, r, x0, y0, x1, y1, piles):
    """Ground piles (ARE containers) for the placements of the items in `piles` {oid: (ITM resref, charges)};
    GemRB draws the item's ground icon, the party picks it up natively."""
    for oid, (res, charges) in sorted(piles.items()):
        k = 0
        for x, y, z, fl, o in r.etab:
            if abs(o) != oid or not (x0 <= x < x1 and y0 <= y < y1):
                continue
            k += 1
            f, offs = r.object_frame(oid)
            bx, by, bw, bh = (x - offs[0], y - offs[1] - z, f.w, f.h) if f is not None else (x - 8, y - 8 - z, 16, 16)
            box = [(max(bx, x0) - x0) * SCALE, (max(by, y0) - y0) * SCALE,
                   (min(bx + bw, x1) - x0) * SCALE, (min(by + bh, y1) - y0) * SCALE]
            # GemRB draws the ground icon at the pile's position: the centre of the sprite DS drew there
            a.containers.append({'name': pile_name(oid, k), 'x': (box[0] + box[2]) // 2, 'y': (box[1] + box[3]) // 2,
                                 'bbox': box, 'items': [(res, charges)]})


def door_name(oid: int) -> str:
    return f'DOOR{oid}'                    # WED/ARE door id of a door group (its lowest oid)


def door_script_name(oid: int) -> str:
    return f'DR{oid}'                      # ARE door script name; not DS<oid>, which a door leaf's actor may have


def _door_tiles(open_img, closed_img, crop, pw):
    """Canvas tile indexes (64 px, row-major, pw px wide) whose 3x-scaled pixels differ between the two
    renders inside the crop box."""
    x0, y0, x1, y1 = crop
    ys, xs = np.nonzero(open_img[y0:y1, x0:x1] != closed_img[y0:y1, x0:x1])
    if not len(ys):
        return set()
    cols = pw // 64
    out = set()
    for a in (0, SCALE - 1):              # the 3x3 block of a pixel spans at most two tiles each way
        for b in (0, SCALE - 1):
            out.update(((ys * SCALE + a) // 64 * cols + (xs * SCALE + b) // 64).tolist())
    return out


def search_cells(gm_cells, origin, sr):
    """Search-map cells (16x12 area px) whose sample point (as the SR map is built) lies in a GMAP cell."""
    x0, y0 = origin
    want = set(gm_cells)
    sh, sw = sr.shape
    out = []
    for cx, cy in sorted(want):
        # sample x = (sx*16+8)//SCALE + x0 lies in [cx*16, cx*16+16): scan the few candidates
        for sy in range(max(0, ((cy * 16 - y0) * SCALE - 6) // 12), min(sh, ((cy * 16 + 16 - y0) * SCALE) // 12 + 1)):
            for sx in range(max(0, ((cx * 16 - x0) * SCALE - 8) // 16), min(sw, ((cx * 16 + 16 - x0) * SCALE) // 16 + 1)):
                if (((sx * 16 + 8) // SCALE + x0) // 16, ((sy * 12 + 6) // SCALE + y0) // 16) == (cx, cy):
                    out.append((sx, sy))
    return out


def are_door(game, wed_name, grp, origin, sr):
    """ARE door dict for a door group (doors.Door list, lowest oid first)."""
    x0, y0 = origin
    to_area = lambda px, py: (int(px - x0) * SCALE, int(py - y0) * SCALE)

    def poly(closed):
        boxes = [b for b in (D.frame_box(game, d, closed) for d in grp) if b]
        if not boxes:                              # no sprite: the cells themselves
            boxes = [(cx * 16, cy * 16, cx * 16 + 16, cy * 16 + 16) for d in grp for cx, cy in d.cells]
        bx0, by0 = to_area(min(b[0] for b in boxes), min(b[1] for b in boxes))
        bx1, by1 = to_area(max(b[2] for b in boxes), max(b[3] for b in boxes))
        return [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]
    if grp[0].scenery:
        # toggled scenery: drawn by the door's tiles (open = rest, closed = toggled), not clickable, no cells
        box = poly(False)
        mid = ((box[0][0] + box[2][0]) // 2, box[2][1])
        return {'name': door_script_name(grp[0].oid), 'wed': wed_name, 'flags': F.DOOR_HIDDEN | F.DOOR_OPEN,
                'open': box, 'closed': poly(True), 'open_ib': [], 'closed_ib': [], 'use': [mid, mid]}
    cells = [c for d in grp for c in d.cells]
    hinges = [d.hinge for d in grp if d.hinge]
    state = grp[0].state
    flags = 0
    if not grp[0].closed:
        flags |= F.DOOR_OPEN
    if state & (D.LOCKED | D.STUCK | D.SECRET):
        flags |= F.DOOR_LOCKED
    # DS stuck/secret (0x0C): unpickable (lock 100, opened by lever/key/dialog); DS locked (0x02) alone: native
    # pickable lock (D.LOCK_DIFF), so Open Locks skill points unlock doors via GemRB's TryPickLock.
    lock = 100 if state & (D.STUCK | D.SECRET) else (D.LOCK_DIFF if state & D.LOCKED else 0)
    # use points: one cell either side of the door's middle cell, across its run (south/north or east/west)
    mx, my = cells[len(cells) // 2]
    horizontal = grp[0].size < 10
    sides = [(mx, my - 1), (mx, my + 1)] if horizontal else [(mx - 1, my), (mx + 1, my)]
    use = [to_area(cx * 16 + 8, cy * 16 + 8) for cx, cy in sides]
    return {'name': door_script_name(grp[0].oid), 'wed': wed_name, 'flags': flags,
            'open': poly(False), 'closed': poly(True),
            'open_ib': search_cells(hinges, origin, sr), 'closed_ib': search_cells(cells, origin, sr),
            'use': use, 'lock': lock}


def cell_door_name(rid: int, x: int, y: int) -> str:
    return f'C{rid:02X}{x:02X}{y:02X}'     # hidden ARE/WED door over one GMAP cell (BLOCK/UNBLOCK_CELL)


def add_cell_doors(area, rid, cells):
    """Hidden ARE doors (no tiles, not clickable) for GMAP cells that scripts block or unblock (REQUEST 10/11).
    Closed = the cell's search-map cells are DOOR_IMPASSABLE. A cell blocked in the GMAP at load starts closed
    and its SR cells are made walkable, so opening it frees them (GemRB keeps the SR terrain bits). Rewrites
    area.wed_spec (WED door entries without tiles) and area.sr; areasrc.dump writes them."""
    x0, y0 = area.crop[:2]
    gm = area.region.gmap
    sr = area.sr
    for cx, cy in sorted(cells):
        name = cell_door_name(rid, cx, cy)
        ib = search_cells([(cx, cy)], (x0, y0), sr)
        if not ib:
            continue                                   # outside the cropped area
        blocked = bool(gm[cy * W + cx] & GM_BLOCK)
        if blocked:
            for sx, sy in ib:
                sr[sy, sx] = 1
        px, py = (cx * 16 - x0) * SCALE, (cy * 16 - y0) * SCALE
        box = [(px, py), (px + 16 * SCALE, py), (px + 16 * SCALE, py + 16 * SCALE), (px, py + 16 * SCALE)]
        mid = (px + 8 * SCALE, py + 8 * SCALE)
        area.doors.append({'name': name, 'wed': name, 'flags': F.DOOR_HIDDEN | (0 if blocked else F.DOOR_OPEN),
                           'open': box, 'closed': box, 'open_ib': [], 'closed_ib': ib, 'use': [mid, mid]})
        area.wed_spec[2].append((name, []))


def convert(game: Game, rid: int, out: str, tag: str = 'D1', full=False, actor_ids=(), write_are=True, piles=None):
    """piles: {oid: (ITM resref, charges)} of items that become ground piles instead of background sprites."""
    piles = piles or {}
    r = Region(game, rid)
    name = area_name(tag, rid)
    # doors become WED/ARE doors: background without them, then drawn open and closed. Doors that host scripts
    # also stay actors (invisible: actors.ActorBuilder.invisible) for their dialogs and handlers.
    door_list = D.region_doors(game, r)
    base = r.render_indexed(walls=True, objects=True, skip=set(actor_ids) | {d.oid for d in door_list} | set(piles))
    img_open, img_closed, img_state = bytearray(base), bytearray(base), bytearray(base)
    for d in door_list:
        D.blit(game, img_open, d, False)
        D.blit(game, img_closed, d, True)
        D.blit(game, img_state, d, d.closed)
    as_np = lambda b: np.frombuffer(bytes(b), np.uint8).reshape(H*T, W*T)
    bg, bg_closed, bg_state = as_np(img_open), as_np(img_closed), as_np(img_state)
    x0, y0, x1, y1 = (0, 0, W*T, H*T) if full else crop_box(r)
    src = bg[y0:y1, x0:x1]
    # scale, then pad to 64-multiples (pad with index of darkest colour)
    ph, pw = -(-(y1 - y0) * SCALE // 64) * 64, -(-(x1 - x0) * SCALE // 64) * 64
    dark = int(np.argmin([sum(c) for c in r.pal]))

    def to_canvas(img):
        big = np.kron(img[y0:y1, x0:x1], np.ones((SCALE, SCALE), np.uint8))
        c = np.full((ph, pw), dark, np.uint8)
        c[:big.shape[0], :big.shape[1]] = big
        return c
    canvas = to_canvas(bg)
    os.makedirs(out, exist_ok=True)
    w_t, h_t = pw // 64, ph // 64
    wr = lambda ext, data: open(os.path.join(out, name + ext), 'wb').write(data)
    # door groups: tiles that change when the group alone closes; their closed look is the all-closed render
    wed_doors, secondary, extra, owner = [], {}, [], {}
    door_groups = []
    if door_list:
        closed_canvas = to_canvas(bg_closed)
        for grp in D.groups(door_list):
            # from the bare background: a closed frame drawn over the open one would keep the open pixels it
            # doesn't cover (toggled scenery's closed frame may even be empty)
            one, mine = bytearray(base), {d.oid for d in grp}
            for d in door_list:
                D.blit(game, one, d, d.oid in mine)
            cells = sorted(_door_tiles(bg, as_np(one), (x0, y0, x1, y1), pw))
            for c in cells:
                if c in owner:
                    print(f'  warning: tile {c} shared by doors {owner[c]} and {grp[0].oid}')
                    continue
                owner[c] = grp[0].oid
                secondary[c] = w_t * h_t + len(extra)
                ty, tx = divmod(c, w_t)
                extra.append(closed_canvas[ty*64:ty*64+64, tx*64:tx*64+64])
            wed_doors.append((door_name(grp[0].oid), cells))
            door_groups.append((door_name(grp[0].oid), grp, cells))
    # closed door tiles at their canvas places (the rest is padding colour): <AREA>_doors.png
    doors_canvas = np.full((ph, pw), dark, np.uint8)
    for c in secondary:
        ty, tx = divmod(c, w_t)
        doors_canvas[ty*64:ty*64+64, tx*64:tx*64+64] = closed_canvas[ty*64:ty*64+64, tx*64:tx*64+64]
    # minimap at original 1x resolution (map window), doors as the region loads them
    mini = np.full((ph // SCALE, pw // SCALE), dark, np.uint8)
    mini[:src.shape[0], :src.shape[1]] = bg_state[y0:y1, x0:x1]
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
    add_piles(a, r, x0, y0, x1, y1, piles)
    a.door_groups = door_groups              # [(WED door name, [doors.Door], tilemap indexes)]
    a.doors = [are_door(game, wname, grp, (x0, y0), sr) for wname, grp, _cells in door_groups]
    # the art stays in memory: add_cell_doors still edits the SR map and WED doors (cell doors are found
    # while translating), then areasrc.dump writes it as png + the yaml's wed spec and Stage B compiles it
    a.sr = sr
    a.art = {'pal': r.pal, 'tiles': canvas, 'doors': doors_canvas, 'mini': mini}
    a.wed_spec = (w_t, h_t, wed_doors)
    if write_are:
        write_art(a, out)
        wr('.ARE', a.build())
    print(f'{name}: {pw}x{ph}px ({w_t}x{h_t} tiles), crop orig {x0},{y0}-{x1},{y1}, entry {ex},{ey}, '
          f'walkable {int((sr == 1).sum())}/{sr.size} cells'
          + (f', {len(door_groups)} doors ({len(extra)} door tiles)' if door_groups else ''))
    return name, (ex, ey), a


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('game'); ap.add_argument('region', help='hex id')
    ap.add_argument('-o', required=True); ap.add_argument('--full', action='store_true')
    a = ap.parse_args()
    convert(Game(a.game), int(a.region, 16), a.o, full=a.full)
