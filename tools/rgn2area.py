"""Convert a Dark Sun region into a GemRB area: TIS + WED + MOS + SR/HT/LM + ARE.

Scope: background (tiles + DS1 walls + non-actor ETAB objects baked in), search map from GMAP,
flat height map, neutral light map, one default entrance; actors/exits/dialogs are added by the caller.

Search-map values (must match override/terrain.2da of the darksun game type):
  1 = walkable            (GMAP 0x00)
  2 = blocked, see-through (GMAP 0x40)
  3 = walkable, opaque     (GMAP 0x80: overhang)
  0 = blocked + opaque     (GMAP 0xC0)
  8 = blocked, only the fog sees through (wall faces: fog_faces, from value 0)
"""
import argparse, copy, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from region import Game, Region, W, H, T, GM_WALLMASK, GM_BLOCK, GM_LOS, wall_x
from ie import formats as F
from plain.areasrc import write_art
import doors as D
import dsimg
import sprites
import areaproj

SCALE = areaproj.SCALE


def area_name(game_tag: str, rid: int) -> str:
    return f'{game_tag}RG{rid:02X}'          # e.g. D1RG2A (6 chars: GemRB appends SR/HT/LM)


def crop_box(region: Region, pad_tiles=2):
    gm = np.frombuffer(region.gmap, np.uint8).reshape(H, W)
    ys, xs = np.where((gm & GM_BLOCK) == 0)
    x0 = max(0, xs.min() - pad_tiles); x1 = min(W, xs.max() + 1 + pad_tiles)
    y0 = max(0, ys.min() - pad_tiles); y1 = min(H, ys.max() + 1 + pad_tiles)
    return x0 * T, y0 * T, x1 * T, y1 * T          # original-pixel box


def to_area(area, px, py):
    """Original pixels -> area pixels of a converted area (clamped into its crop box)."""
    x0, y0, x1, y1 = area.crop
    return areaproj.of(area).to_px(min(max(px, x0), x1 - 1), min(max(py, y0), y1 - 1))


def pickup_ids(gpldata, rid):
    """Object ids the party must be able to pick up in the region: those its MAS script registers PICKUP handlers for
    (CREATE_PICKUP_TRIGGER), and both sides of a USEWITH that MAS 99 registers for every region (DS2's rocks 3506,
    which the note 30048 is tied to)."""
    import re, gpl
    if rid not in gpldata.types.get('MAS ', {}):
        return set()
    return {int(m) for mas, op in ((rid, 'CREATE_PICKUP_TRIGGER'), (99, 'CREATE_USEWITH_TRIGGER'))
            if mas in gpldata.types['MAS '] for ins in gpl.disasm(gpldata, 'MAS ', mas) if ins['op'] == op
            for m in re.findall(r'name\(-(\d+)', ins['args'])}


def pile_name(oid: int, k: int) -> str:
    return f'PK{oid}_{k}'                  # ARE container (ground pile) of the k-th placement of item `oid`


def add_piles(a, r, piles):
    """Ground piles (ARE containers) for the placements of the items in `piles` {oid: (ITM resref, charges)};
    GemRB draws the item's ground icon, the party picks it up natively."""
    x0, y0, x1, y1 = a.crop
    P = a.proj
    for oid, (res, charges) in sorted(piles.items()):
        k = 0
        for x, y, z, fl, o in r.etab:
            if abs(o) != oid or not (x0 <= x < x1 and y0 <= y < y1):
                continue
            k += 1
            f, offs = r.object_frame(oid)
            bx, by, bw, bh = (x - offs[0], y - offs[1] - z, f.w, f.h) if f is not None else (x - 8, y - 8 - z, 16, 16)
            if P.iso:                   # the sprite stands upright at its projected spot, scaled like ds
                ax, ay = P.to_px(x, y)
                l, t = ax + (bx - x) * SCALE, ay + (by - y) * SCALE
                box = [l, t, l + bw * SCALE, t + bh * SCALE]
            else:
                (l, t), (rr, b) = P.to_px(max(bx, x0), max(by, y0)), P.to_px(min(bx + bw, x1), min(by + bh, y1))
                box = [l, t, rr, b]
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


def search_cells(gm_cells, proj, sr):
    """Search-map cells (16x12 area px) whose sample point (as the SR map is built: proj.from_px of the
    cell's centre) lies in a GMAP cell."""
    want = set(gm_cells)
    sh, sw = sr.shape
    out = []
    for cx, cy in sorted(want):
        # scan the search cells under the projected GMAP cell's bounding box
        poly = proj.rect_to_poly(cx * 16, cy * 16, cx * 16 + 16, cy * 16 + 16)
        X0, X1 = min(p[0] for p in poly), max(p[0] for p in poly)
        Y0, Y1 = min(p[1] for p in poly), max(p[1] for p in poly)
        for sy in range(max(0, (Y0 - 6) // 12), min(sh, Y1 // 12 + 1)):
            for sx in range(max(0, (X0 - 8) // 16), min(sw, X1 // 16 + 1)):
                ox, oy = proj.from_px(sx * 16 + 8, sy * 12 + 6)
                if (ox // 16, oy // 16) == (cx, cy):
                    out.append((sx, sy))
    return out


def are_door(game, wed_name, grp, proj, sr, gmap=None):
    """ARE door dict for a door group (doors.Door list, lowest oid first)."""
    to_area = lambda px, py: proj.to_px(int(px), int(py))

    def poly(closed):
        boxes = [b for b in (D.frame_box(game, d, closed) for d in grp) if b]
        if not boxes:                              # no sprite: the cells themselves
            boxes = [(cx * 16, cy * 16, cx * 16 + 16, cy * 16 + 16) for d in grp for cx, cy in d.cells]
        return proj.rect_to_poly(int(min(b[0] for b in boxes)), int(min(b[1] for b in boxes)),
                                 int(max(b[2] for b in boxes)), int(max(b[3] for b in boxes)))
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
    if gmap is not None and not any(gmap[cy * W + cx] & GM_LOS for cx, cy in cells):
        flags |= F.DOOR_TRANSPARENT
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
            'open_ib': search_cells(hinges, proj, sr), 'closed_ib': search_cells(cells, proj, sr),
            'use': use, 'lock': lock}


def cell_door_name(rid: int, x: int, y: int) -> str:
    return f'C{rid:02X}{x:02X}{y:02X}'     # hidden ARE/WED door over one GMAP cell (BLOCK/UNBLOCK_CELL)


def add_cell_doors(area, rid, cells, sight_cells=()):
    """Hidden ARE doors (no tiles, not clickable) for GMAP cells that scripts block or unblock (REQUEST 10-13).
    Closed = the cell's search-map cells are DOOR_IMPASSABLE, plus DOOR_OPAQUE unless DOOR_TRANSPARENT (set
    when neither GMAP nor scripts block sight on the cell). A cell blocked in the GMAP at load (or opaque and
    sight-controlled) has its SR cells made walkable/clear so opening it frees them (GemRB keeps SR terrain
    bits). A doors.SIGHT_ONLY cell gets ground that is impassable but see-through instead: open, it stays a wall.
    Rewrites area.wed_spec (WED door entries without tiles) and area.sr; areasrc.dump writes them."""
    P = area.proj
    gm = area.region.gmap
    sr = area.sr
    sight_cells = set(sight_cells)
    for cx, cy in sorted(cells):
        name = cell_door_name(rid, cx, cy)
        ib = search_cells([(cx, cy)], P, sr)
        if not ib:
            continue                                   # outside the cropped area
        g = gm[cy * W + cx]
        blocked = bool(g & GM_BLOCK)
        opaque = bool(g & GM_LOS)
        has_sight = opaque or (cx, cy) in sight_cells
        sight_only = area.region.game.ds2 and (cx, cy) in D.SIGHT_ONLY.get(rid, ())
        if blocked or (opaque and (cx, cy) in sight_cells):
            for sx, sy in ib:
                sr[sy, sx] = 2 if sight_only else 1
        box = P.rect_to_poly(cx * 16, cy * 16, cx * 16 + 16, cy * 16 + 16)
        mid = P.to_px(cx * 16 + 8, cy * 16 + 8)
        flags = F.DOOR_HIDDEN | (0 if blocked else F.DOOR_OPEN) | (0 if has_sight else F.DOOR_TRANSPARENT)
        area.doors.append({'name': name, 'wed': name, 'flags': flags,
                           'open': box, 'closed': box, 'open_ib': [], 'closed_ib': ib, 'use': [mid, mid]})
        area.wed_spec[2].append((name, []))


def slab_ids(game, rid):
    """The stones of region rid that scripts take away and put back (doors.SLABS)."""
    return D.SLABS.get(rid, {}) if game.ds2 else {}


def add_slabs(area, game, rid, sr):
    """The stones scripts take away and put back (doors.SLABS): per stone a hidden ARE door without tiles over its
    3x3 cells and an area animation with its picture, both named doors.slab_name. The animation lies above the lava's
    palette-cycle animations (not BACKGROUND, but SLAB_HEIGHT) and under every actor; a stone that is not there at the
    start is inactive. The door of a stone that is there comes last: neighbours share a corner cell, and GemRB
    impedes the doors' cells in order when it loads the area."""
    P, placed = area.proj, {}
    for x, y, z, _fl, oid in area.region.etab:
        if abs(oid) in slab_ids(game, rid):
            placed[abs(oid)] = (x, y - z)
    area.slab_art = {}
    for oid in sorted(slab_ids(game, rid), key=lambda o: (o in placed, o)):
        name, cells = D.slab_name(oid), D.slab_cells(rid, oid)
        ib = search_cells(cells, P, sr)
        for sx, sy in ib:
            sr[sy, sx] = 1                             # the closed door blocks them (as in add_cell_doors)
        (l, t), (rr, b) = cells[0], cells[-1]
        box = P.rect_to_poly(l * 16, t * 16, rr * 16 + 16, b * 16 + 16)
        mid = P.to_px(l * 16 + 24, t * 16 + 24)
        area.doors.append({'name': name, 'wed': name, 'open': box, 'closed': box, 'open_ib': [], 'closed_ib': ib,
                           'flags': F.DOOR_HIDDEN | F.DOOR_TRANSPARENT | (F.DOOR_OPEN if oid in placed else 0),
                           'use': [mid, mid]})
        area.wed_spec[2].append((name, []))
        x, y = placed.get(oid, (l * 16 + 8, t * 16 + 8))      # CLONE puts it on its first cell
        _add_picture(area, name, oid, x, y, False, oid in placed)


def _add_picture(area, name, oid, x, y, mirror, active, foreground=(), layer=0, animate=False):
    """An area animation `name` with the picture of object `oid` standing at region pixel (x, y)."""
    f, (hx, hy) = area.region.object_frame(oid)
    frames = [f]
    if animate:
        objects = area.region.game.objex
        bmp = int.from_bytes(objects.get('OJFF', oid)[12:14], 'little')
        frames = dsimg.decode_all_objects(objects.get('BMP ', bmp))
    art = [_picture_art(area, frame, x, y, hx, hy, mirror, foreground) for frame in frames]
    ax, ay = area.proj.to_px(x - hx, y - hy)
    area.animations.append({'name': name, 'x': int(ax), 'y': int(ay), 'art': art if animate else art[0],
                            'flags': SLAB_ANIM | active, 'height': SLAB_HEIGHT + layer})


def _picture_art(area, f, x, y, hx, hy, mirror, foreground):
    px = np.frombuffer(bytes(f.px), np.uint8).reshape(f.h, f.w)
    if mirror:
        px = px[:, ::-1]
    if foreground:
        # Keep the map's paint order. The barrels in D20100 hide all but nine pixels of 1601.
        cover = bytearray(f.w * f.h)
        for ox, oy, oz, flags, other in foreground:
            area.region._blit_obj(cover, f.w, f.h, ox - x + hx, oy - y + hy, oz, flags, abs(other))
        px = np.where(np.frombuffer(cover, np.uint8).reshape(px.shape), 0, px)
    px = np.kron(px, np.ones((SCALE, SCALE), np.uint8))
    key = next((k for k, v in area.slab_art.items() if np.array_equal(v, px)), f'_slab{len(area.slab_art)}.png')
    area.slab_art[key] = px
    return area.name + key


def picture_ids(game, rid):
    """Scenery a script can hide, drawn separately from the map."""
    if not game.ds2 and rid in (0x1C, 0x1D):
        return {1106}  # wind bottle, GPL 17@05f6 and 04be
    ids = D.PICTURES.get(rid, set()) if game.ds2 else set()
    if game.ds2 and rid == 0x38:
        from translate import fans
        return ids.union(range(fans.FIRST, fans.LAST + 1))
    return ids


def add_pictures(area, game, rid, skip):
    """The scenery a script replaces (doors.PICTURES): its picture as an area animation doors.picture_name, on the
    floor like the map picture it is left out of."""
    ids = picture_ids(game, rid)
    if not ids:
        return
    area.picture_points = {}
    seen = {}
    entries = area.region.etab
    # A pile behind another must be complete when the front one goes. Draw the
    # animations in map paint order, retaining ETAB order for copy numbers.
    piles = sorted((e[1], i) for i, e in enumerate(entries) if abs(e[4]) in D.TREASURE_PILES)
    layers = {i: n for n, (_, i) in enumerate(piles)}
    for i, (x, y, z, fl, oid) in enumerate(entries):
        oid = abs(oid)
        if oid in ids:
            k = seen.get(oid, 0)
            seen[oid] = k + 1
            # Region.render_indexed paints in increasing y, breaking ties by ETAB order.
            front = [e for j, e in enumerate(entries) if (e[1], j) > (y, i) and abs(e[4]) not in skip]
            if game.ds2 and oid not in D.PICTURES[rid]:
                from translate import fans
                for name, face, moving in fans.pictures(oid):
                    area.picture_points[name] = f'Obj{oid}_{k}'
                    _add_picture(area, name, fans.FACES[face], x, y - z, False, False, front, animate=moving)
                continue
            name = D.picture_name(oid, k)
            area.picture_points[name] = f'Obj{oid}_{k}'
            _add_picture(area, name, oid, x, y - z, bool(fl & 0x80), True, front, layers.get(i, 0))


SLAB_ANIM = F.ANIM_BACKGROUND & ~0x101      # without ACTIVE and BACKGROUND (AreaAnimation::GetHeight)
SLAB_HEIGHT = -9000                         # Map::DrawMap: below every actor (y >= 0), above BACKGROUND's -9999
FOG_FACE = 8            # terrain.2da: impassable like 0 (stops walks and projectiles), but no NO_SEE
FOG_FACE_ROWS = 14      # at most this many search rows (168 px) of a wall, up from its foot


def fog_faces(area):
    """Search-map copy with the wall faces set to FOG_FACE, so the fog uncovers a wall up to its blocked height
    instead of its lowest cell only (Map::ExploreMapChunk stops a ray at the first NO_SEE cell).

    A face is a blocked + opaque cell (0) whose open neighbours all lie south of it, in a run up from the wall's
    foot. Rays only move away from the viewer, so one that enters a face from the south meets a NO_SEE cell
    before anything open: no room behind is seen. The fog is stored in cells of 32x32 px (2 search cells wide,
    2-3 high), so a face, and the cells a ray can reach from it, must not share a fog cell with an open cell above
    or beside them: the strip of floor behind the wall would show, with whoever stands there. Door cells count as open
    (doors look as before). Iso areas are left alone: their walls come with the rendered scene."""
    sr = area.sr
    if areaproj.of(area).iso:
        return sr
    h, w = sr.shape
    solid = (sr == 0) | (sr == 3)
    room = sr != 0                                     # somebody or something can be seen there
    for d in area.doors:
        for x, y in list(d['closed_ib']) + list(d['open_ib']):
            solid[y, x] = room[y, x] = False
    # leak: the fog cell of (y, x) also holds a room cell above or beside it
    fog_row = np.arange(h) * 12 // 32
    pair = room.copy()                                 # room cells per fog column, seen from both its cells
    n = w // 2 * 2
    pair[:, :n:2] |= room[:, 1:n:2]
    pair[:, 1:n:2] |= room[:, :n:2]
    leak = pair.copy()
    for y in range(1, h):
        if fog_row[y] == fog_row[y - 1]:
            leak[y] |= leak[y - 1]
    closed = np.pad(solid, 1, constant_values=True)
    tight = np.pad(~leak, 1, constant_values=True)
    ok = (sr == 0) & solid & ~leak
    for dy, dx in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1)):
        at = np.s_[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx]
        ok &= closed[at] & tight[at]
    out = sr.copy()
    run = np.zeros(w, int)
    for y in range(h - 2, -1, -1):
        run = np.where(ok[y] & (~solid[y + 1] | (run > 0)) & (run < FOG_FACE_ROWS), run + 1, 0)
        out[y][run > 0] = FOG_FACE
    return out


def _signed_area2(pts):
    n = len(pts)
    return sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))


def _outer_loop(pts_set):
    """Outer boundary polygon (CW in y-down coords, collinear vertices dropped) of a 4-connected pixel set."""
    nxt = {}
    for x, y in pts_set:
        if (x, y - 1) not in pts_set:
            nxt.setdefault((x, y), []).append((x + 1, y))
        if (x + 1, y) not in pts_set:
            nxt.setdefault((x + 1, y), []).append((x + 1, y + 1))
        if (x, y + 1) not in pts_set:
            nxt.setdefault((x + 1, y + 1), []).append((x, y + 1))
        if (x - 1, y) not in pts_set:
            nxt.setdefault((x, y + 1), []).append((x, y))
    loops, used = [], set()
    for u, vs in nxt.items():
        for v in vs:
            if (u, v) in used:
                continue
            loop = [u]
            cur_u, cur_v = u, v
            while True:
                used.add((cur_u, cur_v))
                if cur_v == u:
                    break
                loop.append(cur_v)
                cands = [w for w in nxt[cur_v] if (cur_v, w) not in used]
                if len(cands) == 1:
                    nv = cands[0]
                else:
                    dx, dy = cur_v[0] - cur_u[0], cur_v[1] - cur_u[1]
                    # Keep the interior on the right by preferring a right turn at pinch corners
                    order = [(-dy, dx), (dx, dy), (dy, -dx)]
                    nv = next(w for odx, ody in order for w in cands
                              if (w[0] - cur_v[0], w[1] - cur_v[1]) == (odx, ody))
                cur_u, cur_v = cur_v, nv
            n = len(loop)
            simp = [loop[i] for i in range(n)
                    if (loop[i][0] - loop[i - 1][0]) * (loop[(i + 1) % n][1] - loop[i][1]) !=
                       (loop[i][1] - loop[i - 1][1]) * (loop[(i + 1) % n][0] - loop[i][0])]
            loops.append(simp)
    return max(loops, key=_signed_area2)


def _rdp_open(pts, eps):
    if len(pts) <= 2:
        return list(pts)
    ax, ay = pts[0]
    bx, by = pts[-1]
    dx, dy = bx - ax, by - ay
    d2 = dx * dx + dy * dy
    best_i, best_d = 0, -1.0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        dist = math.hypot(px - ax, py - ay) if d2 == 0 else abs(dx * (py - ay) - dy * (px - ax)) / math.sqrt(d2)
        if dist > best_d:
            best_d, best_i = dist, i
    if best_d > eps:
        return _rdp_open(pts[:best_i + 1], eps)[:-1] + _rdp_open(pts[best_i:], eps)
    return [pts[0], pts[-1]]


def _simplify_poly(pts, eps=1.0):
    """Closed Ramer-Douglas-Peucker simplification (collapses pixel staircases into clean edges)."""
    if len(pts) <= 4:
        return list(pts)
    i0 = min(range(len(pts)), key=lambda i: (pts[i][0], pts[i][1]))
    rot = pts[i0:] + pts[:i0]
    i1 = max(range(len(rot)), key=lambda i: (rot[i][0] - rot[0][0]) ** 2 + (rot[i][1] - rot[0][1]) ** 2)
    out = _rdp_open(rot[:i1 + 1], eps)[:-1] + _rdp_open(rot[i1:] + [rot[0]], eps)[:-1]
    if len(out) >= 3 and _signed_area2(out) > 0:
        xs = [p[0] for p in out]; ys = [p[1] for p in out]
        if max(xs) > min(xs) and max(ys) > min(ys):
            return out
    return list(pts)


def wall_polygons(region: Region, crop, scale=SCALE):
    """WED wall occlusion polygons from DS1 GMAP wall sprites inside `crop` (orig px).

    In DS1 (`draw_objects_and_walls`), every wall on tile row `cy` lies over actors with y < (cy+1)*16
    and under those at or below that line. Adjacent walls on the same row share that baseline, so we
    merge each row's opaque wall pixels, trace connected components, and simplify to (base_y, poly)
    in area coordinates.
    """
    if region.game.ds2:
        return []
    x0, y0, x1, y1 = crop
    out = []
    for cy in range(H):
        y_base = (cy + 1) * T
        if y_base <= y0:
            continue
        frames = []
        for cx in range(W):
            w = region.gmap[cy * W + cx] & GM_WALLMASK
            if not w:
                continue
            f = region.wall_frame(w)
            if f is not None:
                frames.append((cx, f))
        if not frames:
            continue
        y_top = min(y_base - f.h for _, f in frames)
        if y_top >= y1:
            continue
        by0, by1 = max(y_top, y0), min(y_base, y1)
        bx0 = max(min(wall_x(cx, f) for cx, f in frames), x0)
        bx1 = min(max(wall_x(cx, f) + f.w for cx, f in frames), x1)
        if bx1 <= bx0 or by1 <= by0:
            continue
        bw, bh = bx1 - bx0, by1 - by0
        mask = bytearray(bw * bh)
        for cx, f in frames:
            ox, oy = wall_x(cx, f) - bx0, y_base - f.h - by0
            for fy in range(f.h):
                yy = oy + fy
                if not 0 <= yy < bh:
                    continue
                ro, do = fy * f.w, yy * bw + ox
                for fx in range(f.w):
                    xx = ox + fx
                    if f.px[ro + fx] and 0 <= xx < bw:
                        mask[do + fx] = 1
        vis = bytearray(bw * bh)
        base_y = (y_base - y0) * scale
        for py in range(bh):
            row_off = py * bw
            for px in range(bw):
                if not mask[row_off + px] or vis[row_off + px]:
                    continue
                stack = [(px, py)]
                vis[row_off + px] = 1
                comp = set()
                while stack:
                    sx, sy = stack.pop()
                    comp.add((sx, sy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = sx + dx, sy + dy
                        if 0 <= nx < bw and 0 <= ny < bh and mask[ny * bw + nx] and not vis[ny * bw + nx]:
                            vis[ny * bw + nx] = 1
                            stack.append((nx, ny))
                pts = _simplify_poly(_outer_loop(comp))
                poly = [((bx0 + vx - x0) * scale, (by0 + vy - y0) * scale) for vx, vy in pts]
                out.append((base_y, poly))
    return out


# Iso placeholder background (area-iso-pilot-data): the colour each kind of cell or region is drawn in, matched
# to the nearest entry of the region's palette that no palette cycle animates
PLACEHOLDER_RGB = {
    'walk': (200, 172, 116),        # GMAP walkable cell (search map 1)
    'block': (96, 72, 52),          # GM_BLOCK (search map 2)
    'los': (112, 120, 140),         # GM_LOS only (search map 3)
    'solid': (40, 32, 28),          # GM_BLOCK | GM_LOS (search map 0)
    'door_open': (236, 156, 52),    # a door's cells while the door is open
    'door_closed': (184, 36, 28),   # ... while closed
    'line': (64, 52, 40),           # cell outlines
    'travel': (44, 96, 236),        # region outlines: travel (exits)
    'info': (40, 184, 72),          #   info points
    'trap': (176, 60, 200),         #   proximity triggers (move tiles / move boxes)
    'entrance': (252, 252, 252),    # entrance markers
}


def placeholder_colours(pal, cycles):
    """{kind: palette index} for PLACEHOLDER_RGB: nearest unused, uncycled index (never 0)."""
    free = set(range(1, 256)) - {i for f, n, _d in cycles for i in range(f, f + n)}
    out = {}
    for kind, (r, g, b) in PLACEHOLDER_RGB.items():
        k = min(free, key=lambda i: (pal[i][0] - r) ** 2 + (pal[i][1] - g) ** 2 + (pal[i][2] - b) ** 2)
        free.discard(k)
        out[kind] = k
    return out


def placeholder_regions(area):
    """An iso area's placeholder background: outline its regions (travel, info, trap) and mark its entrances,
    on the background and on the closed-door tiles. Called once translation has added the regions."""
    if not areaproj.of(area).iso:
        return
    from PIL import Image, ImageDraw
    pidx = placeholder_colours(area.art['pal'], area.cycles)
    kinds = {0: 'trap', 1: 'info', 2: 'travel'}
    for key in ('tiles', 'doors'):
        im = Image.fromarray(area.art[key])
        dr = ImageDraw.Draw(im)
        for reg in area.regions:
            pts = [tuple(p) for p in reg['poly']]
            if len(pts) >= 2:
                dr.line(pts + pts[:1], fill=pidx[kinds.get(reg['type'], 'trap')], width=3)
        for _n, x, y, *_ in area.entrances:
            dr.line([(x - 8, y - 8), (x + 8, y + 8)], fill=pidx['entrance'], width=3)
            dr.line([(x - 8, y + 8), (x + 8, y - 8)], fill=pidx['entrance'], width=3)
        area.art[key] = np.array(im, np.uint8)


_game = None


def _open_game(data):
    global _game
    _game = Game(data)


def _convert(job):
    args, kw = job
    return convert(_game, *args, **kw)


def convert_all(data, jobs, workers):
    """convert(Game(data), *args, **kw) for each (args, kw) of `jobs`, in worker processes."""
    import sidejob
    return sidejob.spread(_convert, jobs, _open_game, (data,), workers=workers)


# Missing object slot -> donor region. BMPs 652 and 2794 also occur in
# 01 and 3A respectively. For the others use ramps near the surrounding
# sprite colours, including the 3F reds used for the 3D automap.
DS2_OBJECT_DONORS = {
    0x32: {70: 0x3B},
    0x36: {57: 0x01, 51: 0x3A},
    0x38: {93: 0x41, 49: 0x43},
    0x39: {93: 0x41},
    0x3A: dict.fromkeys(range(68, 72), 0x3D),
    0x3D: {55: 0x3F},
    0x3E: {52: 0x3B},
}


def repaint_objects(region, base):
    """Only objects use these missing slots. Remap before copying the door states."""
    magenta = (252, 0, 252)
    cycling = {i for start, n, _ in sprites.ds2_cycles(region.id) for i in range(start, start + n)}
    choices = [i for i, rgb in enumerate(region.pal) if i and rgb != magenta and i not in cycling]
    table = bytearray(range(256))
    donors = DS2_OBJECT_DONORS[region.id]
    palettes = {rid: Region(region.game, rid).pal for rid in set(donors.values())}
    for slot, rid in donors.items():
        if region.pal[slot] == magenta:
            target = palettes[rid][slot]
            table[slot] = min(choices, key=lambda i: sum((x-y)**2 for x, y in zip(region.pal[i], target)))
    return base.translate(table)


def convert(game: Game, rid: int, out: str, tag: str = 'D1', full=False, actor_ids=(), write_are=True, piles=None):
    """piles: {oid: (ITM resref, charges)} of items that become ground piles instead of background sprites."""
    piles = piles or {}
    r = Region(game, rid)
    name = area_name(tag, rid)
    # doors become WED/ARE doors: background without them, then drawn open and closed. Doors that host scripts
    # also stay actors (invisible: actors.ActorBuilder.invisible) for their dialogs and handlers.
    door_list = D.region_doors(game, r)
    skip = set(actor_ids) | {d.oid for d in door_list} | set(piles) | set(slab_ids(game, rid)) | picture_ids(game, rid)
    base = r.render_indexed(walls=True, objects=True, skip=skip)
    if game.ds2 and rid in DS2_OBJECT_DONORS:
        base = repaint_objects(r, base)
    img_open, img_closed, img_state = bytearray(base), bytearray(base), bytearray(base)
    for d in door_list:
        D.blit(game, img_open, d, False)
        D.blit(game, img_closed, d, True)
        D.blit(game, img_state, d, d.closed)
    as_np = lambda b: np.frombuffer(bytes(b), np.uint8).reshape(H*T, W*T)
    bg, bg_closed, bg_state = as_np(img_open), as_np(img_closed), as_np(img_state)
    x0, y0, x1, y1 = (0, 0, W*T, H*T) if full else crop_box(r)
    src = bg[y0:y1, x0:x1]
    P = areaproj.Proj((x0, y0, x1, y1), SCALE, areaproj.is_iso(name))
    # scale, then pad to 64-multiples (pad with index of darkest colour)
    aw, ah = P.size()
    ph, pw = -(-ah // 64) * 64, -(-aw // 64) * 64
    dark = int(np.argmin([sum(c) for c in r.pal]))

    cycles = (list(sprites.BOOT_CYCLES) + sprites.region_cycles(game.resource, rid) if tag == 'D1'
              else sprites.ds2_cycles(rid))
    if P.iso:
        # placeholder background (area-iso-pilot-data): the projected GMAP cell grid drawn flat until the
        # area's rendered scene exists; doors drawn open or closed per group, so the door tiles still work
        pidx = placeholder_colours(r.pal, cycles)
        gm_cls = np.frombuffer(r.gmap, np.uint8).reshape(H, W) & 0xC0
        cls = np.select([gm_cls == 0x00, gm_cls == GM_BLOCK, gm_cls == GM_LOS],
                        [pidx['walk'], pidx['block'], pidx['los']], pidx['solid']).astype(np.uint8)
        door_cells = {d.oid: [(cx, cy) for cx, cy in d.cells if 0 <= cx < W and 0 <= cy < H]
                      for d in door_list if not d.scenery}

        def paint(closed_oids):
            cell = cls.copy()
            for oid, cells in door_cells.items():
                for cx, cy in cells:
                    cell[cy, cx] = pidx['door_closed' if oid in closed_oids else 'door_open']
            c = np.full((ph, pw), dark, np.uint8)
            for Y in range(0, ph, 256):
                ys, xs = np.mgrid[Y:min(Y + 256, ph), 0:pw]
                ox, oy = P.from_px(xs, ys)
                ok = P.inside(ox, oy)
                v = cell[oy[ok] // T, ox[ok] // T]
                edge = (ox[ok] % T == 0) | (oy[ok] % T == 0)       # cell outlines
                c[ys[ok], xs[ok]] = np.where(edge, pidx['line'], v)
            return c
        door_oids = {d.oid for d in door_list}

    def to_canvas(img):
        c = np.full((ph, pw), dark, np.uint8)
        big = img[y0:y1, x0:x1].repeat(SCALE, 0).repeat(SCALE, 1)
        c[:big.shape[0], :big.shape[1]] = big
        return c
    canvas = paint(set()) if P.iso else to_canvas(bg)
    os.makedirs(out, exist_ok=True)
    w_t, h_t = pw // 64, ph // 64
    wr = lambda ext, data: open(os.path.join(out, name + ext), 'wb').write(data)
    # door groups: tiles that change when the group alone closes; their closed look is the all-closed render
    wed_doors, secondary, extra, owner = [], {}, [], {}
    door_groups = []
    if door_list:
        closed_canvas = paint(door_oids) if P.iso else to_canvas(bg_closed)
        for grp in D.groups(door_list):
            # from the bare background: a closed frame drawn over the open one would keep the open pixels it
            # doesn't cover (toggled scenery's closed frame may even be empty)
            one, mine = bytearray(base), {d.oid for d in grp}
            for d in door_list if not P.iso else ():
                D.blit(game, one, d, d.oid in mine)
            if P.iso:                  # the canvas tiles whose projected pixels differ
                ys_, xs_ = np.nonzero(canvas != paint(mine))
                cells = sorted(set((ys_ // 64 * w_t + xs_ // 64).tolist()))
            else:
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
    if P.iso:
        mini = paint({d.oid for d in door_list if d.closed})[::SCALE, ::SCALE][:ph // SCALE, :pw // SCALE].copy()
    else:
        mini = np.full((ph // SCALE, pw // SCALE), dark, np.uint8)
        mini[:src.shape[0], :src.shape[1]] = bg_state[y0:y1, x0:x1]
    # search map: one cell per 16x12 area px; sample GMAP at the original pixel under the cell centre
    sw, sh = w_t * 4, -(-(h_t * 64) // 12)
    gm = np.frombuffer(r.gmap, np.uint8).reshape(H, W)
    sr = np.zeros((sh, sw), np.uint8)
    cys, cxs = np.mgrid[0:sh, 0:sw]
    ox, oy = P.from_px(cxs * 16 + 8, cys * 12 + 6)
    ok = P.inside(ox, oy)                                 # outside the crop (padding, iso corners): blocked
    sr[ok] = np.array([1 if v == 0x00 else 2 if v == 0x40 else 3 if v == 0x80 else 0 for v in range(256)],
                      np.uint8)[gm[oy[ok] // T, ox[ok] // T] & 0xC0]
    # ARE: one entrance at the walkable cell nearest the walkable-area centre
    ys, xs = np.where(sr == 1)
    cy, cx = ys.mean(), xs.mean()
    k = int(np.argmin((ys - cy) ** 2 + (xs - cx) ** 2))
    ex, ey = int(xs[k] * 16 + 8), int(ys[k] * 12 + 6)
    a = F.Area(name, pw, ph)
    a.entrances.append(('Entry', ex, ey, 0))
    # placements of actor objects, in area coordinates
    # (height z lifts the spot up the screen by z original px, in both modes)
    a.placements = [(abs(oid), P.to_px(x, y)[0], P.to_px(x, y)[1] - z * SCALE, bool(fl & 0x80))
                    for x, y, z, fl, oid in r.etab
                    if abs(oid) in actor_ids and x0 <= x < x1 and y0 <= y < y1]
    a.region = r
    a.crop = (x0, y0, x1, y1)
    a.proj = P
    # palette cycling: DS1's boot ranges and the region's RDAT ranges (sprites.region_cycles); DS2's boot
    # ranges and its per-region slot 5 (sprites.ds2_cycles)
    a.cycles = cycles
    add_piles(a, r, piles)
    a.door_groups = door_groups              # [(WED door name, [doors.Door], tilemap indexes)]
    a.doors = [are_door(game, wname, grp, P, sr, r.gmap) for wname, grp, _cells in door_groups]
    # the art stays in memory: add_cell_doors still edits the SR map and WED doors (cell doors are found
    # while translating), then areasrc.dump writes it as png + the yaml's wed spec and Stage B compiles it
    a.sr = sr
    pal = r.pal
    if not game.ds2 and rid in (0x2C, 0x2D):
        # These temples leave the baked braziers' ember slots magenta.
        # Borrow PAL 06's fire ramp without changing the actors' palette.
        pal = pal.copy()
        pal[233:240] = dsimg.palette(game.gpldata.get('PAL ', 0x06))[233:240]
    a.art = {'pal': pal, 'tiles': canvas, 'doors': doors_canvas, 'mini': mini}
    a.wed_spec = (w_t, h_t, wed_doors)
    add_slabs(a, game, rid, sr)
    add_pictures(a, game, rid, skip)
    # DS1 wall sprites occlude a top-down picture; an iso area's walls come with its rendered scene
    a.wed_walls = [] if P.iso else wall_polygons(r, (x0, y0, x1, y1))
    if write_are:
        write_art(a, out)
        wr('.ARE', a.build())
    print(f'{name}: {pw}x{ph}px ({w_t}x{h_t} tiles), crop orig {x0},{y0}-{x1},{y1}, entry {ex},{ey}, '
          f'walkable {int((sr == 1).sum())}/{sr.size} cells'
          + (f', {len(door_groups)} doors ({len(extra)} door tiles)' if door_groups else '')
          + (f', {len(a.wed_walls)} walls' if a.wed_walls else ''))
    return name, (ex, ey), a


def submap_name(game_tag: str, rid: int, i: int) -> str:
    """Sub-area of sub-map i (submaps.table order) of region rid: D2<rid hex><i>, e.g. D23605 (6 chars
    like area_name: GemRB appends SR/HT/LM to it, so 'D2RG36' + index would not fit 8)."""
    return f'{game_tag}{rid:02X}{i:02d}'


from translate.submaps import ALIGN  # noqa: E402  (sub-area origins step by 4 cells)


def _shift_pts(pts, dx, dy):
    return [[x - dx, y - dy] for x, y in pts]


def anchor(kind, it):
    """Area px of the point that decides which sub-map holds object `it` of an area's list `kind`."""
    if kind not in ('doors', 'regions'):
        return it['x'], it['y']
    pts = it['poly'] if kind == 'regions' else it['closed'] or it['open']
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2


def split_submaps(area, rects, names, opened=None, shared=None, claims=()):
    """Cut the sub-maps in `opened` (a set of names; None: all) out of a converted (and translated) area, one area each.

    rects and names list all sub-maps of the area, the ones that stay in it included: a rect of cells (x,y,w,h), or
    the list of rects that together make one part (a DS1 part, submaps.PARTS), whose area is their bounding box.

    Each sub-area's origin is the rect's corner snapped down to ALIGN cells of the area grid, so tiles,
    search-map cells and door tile indexes move by whole units; the pixels and search cells outside the
    rect are painted dark / blocked. Actors, doors, containers, info and travel regions go to the
    smallest rect that holds their cell (overlapping rects: the most specific room wins); entrances go
    to every rect that holds them. What lies in the area's first cell stays: DS2 parks things there. `area`
    keeps its objects: submap_rooms.World still needs to know where they stand, submap_rooms.write_rooms takes
    them out after it. shared: per area (wall rects it shows but nobody walks on, rects it shows and walks on
    besides its own; submaps.Part). claims: [(rect, index of the rect that owns its cells)], before the smallest
    (submaps.CLAIMS). Returns the sub-areas."""
    assert not areaproj.of(area).iso, f'{area.name}: sub-maps cut a ds-mode area only'
    cell = T * SCALE
    x0, y0, x1, y1 = area.crop
    cx0, cy0, cx1, cy1 = x0 // T, y0 // T, x1 // T, y1 // T

    def clipped(cells):
        out = []
        for rx, ry, rw, rh in cells:
            a, b = max(rx, cx0) - cx0, max(ry, cy0) - cy0
            c, d = min(rx + rw, cx1) - cx0, min(ry + rh, cy1) - cy0
            if a < c and b < d:
                out.append((a, b, c, d))
        return out
    parts, clip, extra = [], [], []                      # each area's rects in area cells, clipped to the crop; their box
    for rect, (walls, ground) in zip(rects, shared or [((), ())] * len(rects)):
        own = clipped([rect] if isinstance(rect[0], int) else rect)
        parts.append(own)
        extra.append((clipped(walls), clipped(ground)))
        box = own + extra[-1][0] + extra[-1][1]
        clip.append((min(q[0] for q in box), min(q[1] for q in box), max(q[2] for q in box), max(q[3] for q in box))
                    if own else None)

    def owner(px, py):
        cx, cy = int(px) // cell, int(py) // cell
        for (x, y, w, h), i in claims:
            if x <= cx + cx0 < x + w and y <= cy + cy0 < y + h:
                return i
        best = None
        for i, own in enumerate(parts if (cx, cy) != (0, 0) else ()):
            if any(r[0] <= cx < r[2] and r[1] <= cy < r[3] for r in own):
                size = sum((r[2] - r[0]) * (r[3] - r[1]) for r in own)
                if best is None or size < best[0]:
                    best = (size, i)
        return best and best[1]

    # The top left of a vein can be in a different room (PC1927 in D23801, its point in D23807).
    pictures = getattr(area, 'picture_points', {})
    points = {it['name']: anchor('regions', it) for it in area.regions if 'name' in it} if pictures else {}
    where = {k: [] for k in ('actors', 'doors', 'containers', 'regions', 'animations')}
    for k, items in where.items():
        for it in getattr(area, k):
            point = pictures.get(it.get('name')) if k == 'animations' else None
            items.append(owner(*(points.get(point) or anchor(k, it))))
    pal = area.art['pal']
    dark = int(np.argmin([sum(c) for c in pal]))
    w_old = area.wed_spec[0]
    out = []
    for i, (r, name) in enumerate(zip(clip, names)):
        if opened is not None and name not in opened:
            continue
        if r is None:
            print(f'  warning: {name}: rect {rects[i]} lies outside {area.name}\'s crop')
            continue
        ax, ay = r[0] // ALIGN * ALIGN, r[1] // ALIGN * ALIGN
        X0, Y0 = ax * cell, ay * cell
        pw, ph = -(-(r[2] * cell - X0) // 64) * 64, -(-(r[3] * cell - Y0) // 64) * 64
        bx0, by0, bx1, by1 = r[0] * cell - X0, r[1] * cell - Y0, r[2] * cell - X0, r[3] * cell - Y0
        s = F.Area(name, pw, ph)
        for k in ('flags', 'area_type', 'script', 'songs', 'cycles', 'region'):
            setattr(s, k, copy.deepcopy(getattr(area, k, None)))
        s.crop = (x0 + X0 // SCALE, y0 + Y0 // SCALE, x0 + (X0 + pw) // SCALE, y0 + (Y0 + ph) // SCALE)
        s.proj = areaproj.Proj(s.crop, SCALE)
        s.parent = area.name
        tiles = area.art['tiles'][Y0:Y0 + ph, X0:X0 + pw].copy()
        px = lambda cells: [(a * cell - X0, b * cell - Y0, c * cell - X0, d * cell - Y0) for a, b, c, d in cells]
        own, ground = px(parts[i]), px(extra[i][1])
        seen = own + ground + px(extra[i][0])
        keep = np.zeros(tiles.shape, bool)
        for a, b, c, d in seen:
            keep[b:d, a:c] = True
        tiles[~keep] = dark
        mini = area.art['mini'][Y0 // SCALE:(Y0 + ph) // SCALE, X0 // SCALE:(X0 + pw) // SCALE].copy()
        mkeep = np.zeros(mini.shape, bool)
        for a, b, c, d in seen:
            mkeep[b // SCALE:d // SCALE, a // SCALE:c // SCALE] = True
        mini[~mkeep] = dark
        sw, sh, sx, sy = pw // 16, -(-ph // 12), X0 // 16, Y0 // 12
        sr = np.zeros((sh, sw), np.uint8)
        part = area.sr[sy:sy + sh, sx:sx + sw]
        sr[:part.shape[0], :part.shape[1]] = part
        skeep = np.zeros(sr.shape, bool)
        for a, b, c, d in own + ground:
            skeep[b // 12:-(-d // 12), a // 16:-(-c // 16)] = True
        sr[~skeep] = 0
        s.sr = sr
        s.art = {'pal': pal, 'tiles': tiles, 'doors': area.art['doors'][Y0:Y0 + ph, X0:X0 + pw].copy(), 'mini': mini}
        inside = lambda x, y: any(a <= x - X0 < c and b <= y - Y0 < d for a, b, c, d in own)
        for k, owners in where.items():
            for it, o in zip(getattr(area, k), owners):
                if o != i:
                    continue
                it = copy.deepcopy(it)
                if k == 'doors':
                    for pk in ('open', 'closed', 'use'):
                        it[pk] = _shift_pts(it[pk], X0, Y0)
                    for ib in ('open_ib', 'closed_ib'):
                        it[ib] = [[x - sx, y - sy] for x, y in it[ib]]
                elif k == 'regions':
                    # clamped into the sub-area (its centre lies inside, so the box keeps a size)
                    it['poly'] = [[min(max(x, 0), pw), min(max(y, 0), ph)] for x, y in _shift_pts(it['poly'], X0, Y0)]
                    if it.get('use_x') or it.get('use_y'):
                        it['use_x'], it['use_y'] = it['use_x'] - X0, it['use_y'] - Y0
                    if 'launch_x' in it:
                        it['launch_x'], it['launch_y'] = it['launch_x'] - X0, it['launch_y'] - Y0
                else:
                    it['x'], it['y'] = it['x'] - X0, it['y'] - Y0
                    if k == 'containers':
                        l, t, rr, b = it['bbox']
                        it['bbox'] = [l - X0, t - Y0, rr - X0, b - Y0]
                getattr(s, k).append(it)
        # the WED doors of this sub-area's ARE doors (cell doors included), their tiles moved to the new grid
        mine = {d['wed'] for d in s.doors}
        wed_doors = []
        for wname, cells in area.wed_spec[2]:
            if wname not in mine:
                continue
            moved = []
            for c in cells:
                ty, tx = divmod(c, w_old)
                ty, tx = ty - Y0 // 64, tx - X0 // 64
                if 0 <= ty < ph // 64 and 0 <= tx < pw // 64:
                    moved.append(ty * (pw // 64) + tx)
            wed_doors.append((wname, moved))
        s.wed_spec = (pw // 64, ph // 64, wed_doors)
        s.wed_walls = [(by - Y0, _shift_pts(pts, X0, Y0)) for by, pts in getattr(area, 'wed_walls', ()) or ()
                       if all(inside(x, y) for x, y in pts)
                       or seen != own and all(any(a <= x - X0 <= c and b <= y - Y0 <= d for a, b, c, d in seen) for x, y in pts)]
        # entrances: an Entry at the walkable cell nearest the rect's centre (as convert) that lies in no
        # region (a party loaded onto a move trigger runs its script: D23B07's D2RG3B00 opens a dialog), then
        # the region's named entrances inside the rect
        free = sr == 1
        for reg in s.regions:
            xs_, ys_ = [p[0] for p in reg['poly']], [p[1] for p in reg['poly']]
            free[min(ys_) // 12:max(ys_) // 12 + 1, min(xs_) // 16:max(xs_) // 16 + 1] = False
        ys, xs = np.where(free if free.any() else sr == 1)
        mx, my = (bx0 + bx1) / 2, (by0 + by1) / 2
        if len(xs):
            k = int(np.argmin((xs * 16 + 8 - mx) ** 2 + (ys * 12 + 6 - my) ** 2))
            s.entrances.append(('Entry', int(xs[k] * 16 + 8), int(ys[k] * 12 + 6), 0))
        else:
            s.entrances.append(('Entry', int(mx), int(my), 0))
        s.entrances += [(n, x - X0, y - Y0, o) for n, x, y, o in area.entrances if n != 'Entry' and inside(x, y)]
        out.append(s)
    # Keep the shared art on the parent, but only draw the picture where the point can switch it off.
    if pictures:
        moved = {an['name'] for s in out for an in s.animations if an['name'] in pictures}
        area.animations = [an for an in area.animations if an['name'] not in moved]
    return out


def cut_parts(area, rects, walls=(), ground=(), stand=()):
    """Take the ground of the DS1 parts or DS2 rooms (rects of cells) that are areas of their own out of their region
    area: dark and blocked, without their walls, doors and entrances. (Who and what stands there:
    submap_rooms.write_rooms.) The picture stays in the `walls` and `ground` rects, the search map in `ground`
    (submaps.Part) and `stand`, the entrances in `stand` (submap_rooms.room_cut: where a party lands)."""
    cell, (x0, y0) = T * SCALE, area.crop[:2]
    dark = int(np.argmin([sum(c) for c in area.art['pal']]))
    px = lambda cells: [(max(x * cell - x0 * SCALE, 0), max(y * cell - y0 * SCALE, 0), (x + w) * cell - x0 * SCALE,
                         (y + h) * cell - y0 * SCALE) for x, y, w, h in cells]
    boxes, seen = px(rects), px(tuple(walls) + tuple(ground))
    gone = lambda x, y: any(a <= x < c and b <= y < d for a, b, c, d in boxes)
    (mh, mw), th, tw = area.art['mini'].shape[:2], *(n // SCALE for n in area.art['tiles'].shape[:2])
    foot = area.crop[3] - y0                              # below it the tiles are padding, but DS2's map picture has its stone
    row, col = lambda v: v // SCALE * mh // th, lambda v: v // SCALE * mw // tw   # DS2's picture is no 1/SCALE copy (DS1's is)
    mini = lambda a, b, c, d: np.s_[row(b):row(d) if d < foot * SCALE else mh, col(a):col(c)]
    held = [(k, np.s_[b:d, a:c]) for a, b, c, d in seen for k in ('tiles', 'doors')] + [('mini', mini(*q)) for q in seen]
    held = [(area.art[k], at, area.art[k][at].copy()) for k, at in held]
    held += [(area.sr, at, area.sr[at].copy()) for a, b, c, d in px(tuple(ground) + tuple(stand)) for at in [np.s_[b // 12:d // 12, a // 16:c // 16]]]
    for a, b, c, d in boxes:
        area.art['tiles'][b:d, a:c] = dark
        area.art['doors'][b:d, a:c] = dark
        area.art['mini'][mini(a, b, c, d)] = dark
        area.sr[b // 12:d // 12, a // 16:c // 16] = 0
    for art, at, old in held:
        art[at] = old

    def door_gone(door):
        pts = door['closed'] or door['open']
        return gone(*((min(p[k] for p in pts) + max(p[k] for p in pts)) // 2 for k in (0, 1)))

    out = {x['wed'] for x in area.doors if door_gone(x)}
    area.doors = [x for x in area.doors if x['wed'] not in out]
    w, h, wed_doors = area.wed_spec
    area.wed_spec = (w, h, [x for x in wed_doors if x[0] not in out])
    on = lambda p, cells: any(a <= p[0] <= c and b <= p[1] <= d for a, b, c, d in cells)
    area.wed_walls = [(y, pts) for y, pts in area.wed_walls if not all(gone(*p) for p in pts)
                      or seen and all(on(p, seen) for p in pts)]
    area.entrances = [e for e in area.entrances if e[0] == 'Entry' or not gone(e[1], e[2]) or on(e[1:3], px(stand))]


def _cells(shape, rects, crop, cw, ch):
    """Mask over a grid (cw, ch units per DS cell) of the area cropped at `crop`: the cells the rects hold."""
    out = np.zeros(shape, bool)
    for x, y, w, h in rects:
        x, y = x - crop[0] // T, y - crop[1] // T
        out[max(y * ch, 0):max((y + h) * ch, 0), max(x * cw, 0):max((x + w) * cw, 0)] = True
    return out


def _dimmed(area):
    """{palette index: the nearest colour at DIM of its light}, no cycling colours (they would flicker)."""
    pal = np.array(area.art['pal'], float)
    cyc = {i for f, n, *_ in area.cycles or () for i in range(f, f + n)}
    ok = np.array([i for i in range(1, 256) if i not in cyc])
    return np.array([ok[np.argmin(((pal[ok] - c * DIM) ** 2).sum(1))] for c in pal], np.uint8)


DIM = 0.4               # light left in a house's rooms seen from the street (user, 2026-12-23: 'dark', no roof)
WAY_CURSOR = 30         # the exits' cursor


WAY_GAP = (40, 32, 24)  # px between the spots of a doorway's arrivals and from a resident, the widest that has room


def way_spots(area, box, at):
    """Where Players 1-6 stand after a doorway: `at` (px) or the nearest ground to it, each on a spot of their own and
    clear of the area's creatures. Nobody stands between Player1 and the middle of the doorway (`box`, px rect): in a
    fight GemRB pushes nobody aside (GA_CAN_BUMP), and the villager 39 px from the arrival kept him in the house for
    good (doorway-arrival-crowd-stuck). Distances count y as 4/3, as GemRB's circles do."""
    far = lambda x, y, q: np.hypot(x - q[0], (y - q[1]) * 4 / 3)
    walk = (area.sr == 1) | (area.sr == 3)
    ys, xs = np.mgrid[:walk.shape[0], :walk.shape[1]]
    X, Y = xs * 16 + 8, ys * 12 + 6
    rect = lambda pts: (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    within = lambda r, m=0: (X >= r[0] - m) & (X < r[2] + m) & (Y >= r[1] - m) & (Y < r[3] + m)
    for d in area.doors:                                  # not behind a door that may be shut
        if d['closed']:
            walk = walk & ~within(rect(d['closed']), 8)
    ok = np.zeros_like(walk)                              # ground joined to the arrival, off the triggers near it
    first = np.where(walk, far(X, Y, at), np.inf)
    todo = [np.unravel_index(np.argmin(first), walk.shape)]
    ok[todo[0]] = True
    while todo:
        r, c = todo.pop()
        for q in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= q[0] < walk.shape[0] and 0 <= q[1] < walk.shape[1] and walk[q] and not ok[q]:
                ok[q] = True
                todo.append(q)
    ok &= ~within(box, 40)
    for q in area.regions:
        r = rect(q['poly'])
        if not (r[0] <= at[0] < r[2] and r[1] <= at[1] < r[3]):
            ok &= ~within(r, 8)
    door = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)

    def aside(q, p, x, y):
        """How far q is from the line p - door (px arrays or numbers)."""
        p, d, q = (p[0], p[1] * 4 / 3), (door[0], door[1] * 4 / 3), (q[0], q[1] * 4 / 3)
        vx, vy = d[0] - p[0], d[1] - p[1]
        t = np.clip(((q[0] - p[0]) * vx + (q[1] - p[1]) * vy) / np.maximum(vx * vx + vy * vy, 1), 0, 1)
        return np.hypot(q[0] - p[0] - t * vx, q[1] - p[1] - t * vy)

    who = [(a['x'], a['y']) for a in area.actors]
    for gap in WAY_GAP:
        free = ok.copy()
        for q in who:
            free &= far(X, Y, q) >= gap
        spots = []
        for k in range(6):
            can = free.copy()
            if k:
                can &= aside((X, Y), spots[0], X, Y) >= gap
                for q in spots:
                    can &= far(X, Y, q) >= gap
            else:
                for q in who:
                    can &= aside(q, (X, Y), X, Y) >= gap
            if not can.any():
                break
            c = np.unravel_index(np.argmin(np.where(can, far(X, Y, at), np.inf)), can.shape)
            spots.append((int(X[c]), int(Y[c])))
        if len(spots) == 6:
            return spots
    raise ValueError(f'{area.name}: no room for the party at the doorway {box}')


def way_script(name, here, there, spots):
    """Both regions of a doorway run this: the party goes through together, as DS1's leader takes it. The exit region
    fires for whoever clicked it, the trap for Player1 walking in (gemrb-facts: walking into an exit never travels).
    First the orders of everyone busy are cleared: ActionOverride ends only the action that runs, and one queued behind
    it (DSAttackRepeat's second attack) would come before the move. ClearActions also ends hiding, so not for who hides
    (3 = MS_STEALTH; an attack has ended it)."""
    block = lambda who: (''.join(f'IF\n  Entered({who})\n  AreaCheckObject("{here}",Player1)\n  AreaCheckObject("{here}",Player{k})\n'
                                 f'  !ObjectActionListEmpty(Player{k})\n  !ModalStateObject(Player{k},3)\nTHEN\n  RESPONSE #100\n'
                                 f'    ClearActions(Player{k})\n    Continue()\nEND\n\n' for k in range(1, 7))
                         + f'IF\n  Entered({who})\n  AreaCheckObject("{here}",Player1)\nTHEN\n  RESPONSE #100\n'
                         + ''.join(f'    ActionOverride(Player{k},LeaveAreaLUA("{there}","",[{x}.{y}],0))\n' for k, (x, y) in enumerate(spots, 1)) + 'END\n')
    return f'// {name}: the doorway between {here} and {there} (rgn2area.add_ways, submaps.PARTS)\n\n' + block(
        '[ANYONE]' if name[6] == 'X' else 'Player1')


def add_ways(street, house, part, first):
    """A house of a street map (submaps.PARTS with rooms and ways): the street shows its rooms dimmed and shuts them to
    walkers (not to sight), the house keeps only the ground of its rooms and doorways, and each doorway gets an exit and
    a walk-in region on both sides. first: how many doorways the region's earlier houses have.
    Returns the regions' scripts {name: text}."""
    box = [w.box for w in part.ways]
    dim, shape = _dimmed(street), street.art['tiles'].shape
    for key, unit in (('tiles', T * SCALE), ('doors', T * SCALE), ('mini', T)):
        art = street.art[key]
        inside = _cells(art.shape, part.rooms, street.crop, unit, unit)
        art[inside] = dim[art[inside]]
    walk = _cells(street.sr.shape, part.rooms, street.crop, 3, 4) & ~_cells(street.sr.shape, box, street.crop, 3, 4)
    street.sr[walk & (street.sr == 1)] = 2
    gone = lambda x, y: any(a <= x // (T * SCALE) + street.crop[0] // T < a + w and b <= y // (T * SCALE) + street.crop[1] // T < b + h
                            for a, b, w, h in part.rooms)
    mid = lambda pts: tuple((min(p[k] for p in pts) + max(p[k] for p in pts)) // 2 for k in (0, 1))
    out = {d['wed'] for d in street.doors if gone(*mid(d['closed'] or d['open']))}
    street.doors = [d for d in street.doors if d['wed'] not in out]
    w, h, wed = street.wed_spec
    street.wed_spec = (w, h, [d for d in wed if d[0] not in out])
    if part.ways:                                         # an entrance in a room moves out in front of its doorway
        px = [(v - street.crop[j] // T) * T * SCALE + T * SCALE // 2 for j, v in enumerate(part.ways[0].outside)]
        street.entrances = [(e[0], *px, e[3]) if gone(e[1], e[2]) else e for e in street.entrances]
    house.sr[~_cells(house.sr.shape, (*part.rooms, *box), house.crop, 3, 4) & (house.sr != 0)] = 0
    scripts = {}
    for k, way in enumerate(part.ways):
        for here, there, to in ((street, house, way.inside), (house, street, way.outside)):
            at = lambda a, c: [(c[j] - a.crop[j] // T) * T * SCALE for j in (0, 1)]
            far_end = (way.box[0] + way.box[2], way.box[1] + way.box[3])
            spots = way_spots(there, (*at(there, way.box), *at(there, far_end)), [v + T * SCALE // 2 for v in at(there, to)])
            (x0, y0), (x1, y1) = at(here, way.box), at(here, (way.box[0] + way.box[2], way.box[1] + way.box[3]))
            poly = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
            for kind, more in (('X', {'type': 2, 'cursor': WAY_CURSOR, 'dest_area': '', 'dest_entrance': ''}),
                               ('P', {'type': 0, 'trapped': 1, 'flags': 3})):
                name = f'{here.name}{kind}{np.base_repr(k + (first if here is street else 0), 36)}'     # 8 characters
                assert name not in {q.get('script') for q in here.regions}, f'{name}: another region runs a script of that name'
                here.regions.append({'name': f'Way{name[6:]}', 'poly': [list(p) for p in poly], 'script': name, **more})
                scripts[name] = way_script(name, here.name, there.name, spots)
    return scripts


def split_parts(areas):
    """One area per DS1 part (submaps.PARTS) of the converted region areas {region: area}."""
    from translate import submaps
    out = []
    for r in sorted(set(submaps.PARTS) & set(areas)):
        if areaproj.of(areas[r]).iso:                      # its rendered scene is made of the whole region
            continue
        parts = submaps.PARTS[r]
        subs = split_submaps(areas[r], [p.rects for p in parts], [submap_name('D1', r, i) for i in range(len(parts))],
                             shared=[(p.walls, p.ground) for p in parts])
        out += subs
        print(f'  {areas[r].name}: ' + ', '.join(f'{s.name} ({p.name})' for s, p in zip(subs, parts)))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('game'); ap.add_argument('region', help='hex id')
    ap.add_argument('-o', required=True); ap.add_argument('--full', action='store_true')
    a = ap.parse_args()
    convert(Game(a.game), int(a.region, 16), a.o, full=a.full)
