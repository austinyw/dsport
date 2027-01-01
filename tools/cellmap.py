"""One table per area with what a Dark Sun cell is there (task gpl-sites-distances): S_<AREA>.2da, read by
GUIScripts/darksun/DSExpr.py for GPL expressions computed in the game (translate/runtime.py). S_AREAS.2da lists the
areas that have one.

A dialog can be used in several areas, and a sub-area (submaps.PARTS, OPEN_ROOMS) has an origin of its own, so the
translator can't write an area's geometry into the expression.
  AT    <x0.y0.scale>  area pixels // scale + x0,y0 = DS pixels of the region (a cell is 16 of them)
  CROP  <x0.y0.x1.y1>  the region area's crop box, as runtime._Encoder.corners writes it
  R<nn> <32 hex digits> row nn of the region's GMAP 0x80 cells (they block GET_LOS), cell 0 in the highest bit,
                       without the cells below
  O<oid> <x.y,...>     where the region places object <oid> when it is no actor (scenery, doors)
  A<oid> <name.x.y,..> creatures <oid> of the region that stand in another area cut from it (an open room, or its rest):
                       for DS they are on the same map, so a RANGE finds them as long as they live
  <door> <x.y,...>     the cells a door that blocks sight shuts (DSUN.EXE 6BB8: a closed door sets 0x80 on its
                       cells, an open one clears it; REQUEST 10-13 cells have hidden doors)
"""
import os

from ie import formats as F
from region import GM_LOS, H, W

CELL = 16


def door_cells(door, at, scale):
    """The DS cells of an area door's closed search-map cells (16x12 area px)."""
    return sorted({((sx * 16 + 8) // scale // CELL + at[0] // CELL, (sy * 12 + 6) // scale // CELL + at[1] // CELL)
                   for sx, sy in door.get('closed_ib', ())})


def table(area, at, crop, gmap, etab, parts):
    """parts: the areas the region was cut into (submap_rooms.room_cut moves each creature to its room)."""
    scale = area.proj.scale
    doors = {d['name']: door_cells(d, at, scale) for d in area.doors if not d['flags'] & F.DOOR_TRANSPARENT}
    doors = {n: c for n, c in doors.items() if c}
    held = {c for cells in doors.values() for c in cells}
    out = ['2DA V1.0', '0', '     VALUE', f'AT {at[0]}.{at[1]}.{scale}', 'CROP ' + '.'.join(str(v) for v in crop)]
    for y in range(H):
        bits = 0
        for x in range(W):
            bits = bits << 1 | (bool(gmap[y * W + x] & GM_LOS) and (x, y) not in held)
        if bits:
            out.append(f'R{y:02d} {bits:0{W // 4}x}')
    out += [f'{n} ' + ','.join(f'{x}.{y}' for x, y in c) for n, c in sorted(doors.items())]
    placed, actors, away = {}, {a.get('oid') for p in parts for a in p.actors}, {}
    for x, y, _z, _fl, oid in etab:
        # The Ruby rocks never move. Their area continuations measure debris
        # from the original cell after the dying actor loses its script name.
        if abs(oid) not in actors or (area.name == 'D2RG3F' and 5035 <= abs(oid) <= 5041):
            placed.setdefault(abs(oid), []).append(f'{x // CELL}.{y // CELL}')
    out += [f'O{o} ' + ','.join(c) for o, c in sorted(placed.items())]
    for p in parts:
        for a in p.actors if p is not area else ():
            if a.get('oid', 0) > 0:
                x, y = ((a[k] // p.proj.scale + o) // CELL for k, o in zip('xy', p.proj.crop))
                away.setdefault(a['oid'], []).append(f"{a.get('script_name') or 'DS%d' % a['oid']}.{x}.{y}")
    out += [f'A{o} ' + ','.join(c) for o, c in sorted(away.items())]
    if area.name.startswith('D1'):
        # MapControl converts even clicks in the margins of a centred MOS.
        # Use the actual WED bounds, including on areas cut from the region.
        w, h = area.wed_spec[:2]
        out.append(f'MAPSIZE {w * 64}.{h * 64}')
    return '\n'.join(out) + '\n'


def write(areas, subs, bino):
    """areas: {region: area}; subs: the sub-areas that were cut out of them -> count of tables."""
    todo = [(a, a) for a in areas.values()] + [(s, areas[int(s.name[2:4], 16)]) for s in subs]
    todo = [(a, region) for a, region in todo if not region.proj.iso]
    parts = {}
    for a, region in todo:
        parts.setdefault(region.name, []).append(a)
    for a, region in todo:
        with open(os.path.join(bino, f's_{a.name}.2da'.lower()), 'w', encoding='ascii', newline='\n') as f:
            f.write(table(a, a.proj.crop[:2], region.proj.crop, region.region.gmap, region.region.etab, parts[region.name]))
    with open(os.path.join(bino, 's_areas.2da'), 'w', encoding='ascii', newline='\n') as f:
        f.write('2DA V1.0\n0\n     VALUE\n' + ''.join(f'{a.name} 1\n' for a, _region in todo))
    return len(todo)
