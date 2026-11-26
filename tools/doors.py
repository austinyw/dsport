"""DS1 doors per region: leaves, state, size, cells and the BMP frames for closed and open.

A door is an ETAB object whose OJFF number is 0x46A-0x49C or 0x803-0x898 (DSUN.EXE 6BB8:0B33; see
.okf/reference/dark-sun-data-formats.md "Doors"). Its RDFF item record holds the state (+0x0F, `flags`:
1 closed, 2 locked, 4 stuck, 8 secret) and the size (+0x0E, `charges`: 0-9 extra cells east, 10+ = n-10
extra cells south). SCMD slot 1 is closed, 2 opening (ends open), 3 closing; the last frame of each
sequence is the resting frame. "Toggle" doors (every slot starts at the same record, header byte 0x44 set,
e.g. the arena pen gate 2059) are worked with REQUEST 5 instead: slot 0 is their resting frame and the 0x44
sequence the toggled one; which of the two is closed is not in the data (2059: toggled = closed).

usage: doors.py --list [region hex ...]
"""
import argparse, json, os, struct, sys
from dataclasses import dataclass, field
sys.path.insert(0, os.path.dirname(__file__))
from region import Game, Region, W, H, T, GM_BLOCK, _blit
import dsimg
import scmd

DSPORT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORDS = os.path.join(DSPORT, 'extract', 'ds1', 'records', 'item_records.json')
CLOSED, LOCKED, STUCK, SECRET = 0x01, 0x02, 0x04, 0x08
# toggle doors whose toggled (0x44) frame is the closed one; the others rest closed in slot 0
TOGGLED_IS_CLOSED = {2059}


def is_door(oid: int) -> bool:
    return 0x46A <= oid <= 0x49C or 0x803 <= oid <= 0x898


def other_leaf_number(oid: int) -> int:
    return oid + 1 if oid & 1 else oid - 1


@dataclass
class Door:
    oid: int
    x: int                      # ETAB world position (original pixels)
    y: int
    z: int
    mirror: bool
    state: int                  # RDFF +0x0F
    size: int                   # RDFF +0x0E
    bmp: int
    closed_frame: tuple         # (BMP frame, hot spot x, hot spot y)
    open_frame: tuple
    toggle: bool = False        # worked by REQUEST 5 rather than SET_DOOR / use
    other: int | None = None    # other leaf of a double door, if placed in the region
    cells: list = field(default_factory=list)   # GMAP cells blocked while closed
    hinge: tuple | None = None  # cell that stays blocked while open

    @property
    def closed(self):
        return bool(self.state & (CLOSED | LOCKED))

    def flags_text(self):
        return '|'.join(n for b, n in ((CLOSED, 'closed'), (LOCKED, 'locked'), (STUCK, 'stuck'),
                                       (SECRET, 'secret')) if self.state & b) or 'open'


def _last(recs, start, anchor):
    """Resting (frame, hx, hy) at the end of the sequence starting at record `start`."""
    seq = scmd.sequence(recs, start)
    if not seq:
        return (0,) + anchor
    fr, _dl, _mir, hx, hy, _fl = seq[-1]
    return (fr, hx, hy)


def _frames(game: Game, oid: int):
    oj = game.objex.get('OJFF', oid)
    ax, ay = struct.unpack_from('<hh', oj, 2)
    bmp, sc = struct.unpack_from('<Hh', oj, 12)
    if sc <= 0:
        return bmp, (0, ax, ay), (0, ax, ay), False
    b = game.objex.get('SCMD', sc)
    starts, recs = scmd.parse(b)
    if len(set(starts[:4])) == 1 and b[0x44]:
        rest, toggled = _last(recs, starts[0], (ax, ay)), _last(recs, b[0x44], (ax, ay))
        if oid in TOGGLED_IS_CLOSED:
            return bmp, toggled, rest, True
        return bmp, rest, toggled, True
    return bmp, _last(recs, starts[1], (ax, ay)), _last(recs, starts[2], (ax, ay)), False


def _cells(x, y, size):
    cx, cy = x // 16, y // 16
    if size >= 10:
        return [(cx, cy + i) for i in range(size - 10 + 1)]
    return [(cx + i, cy) for i in range(size + 1)]


_records = None


def records():
    global _records
    if _records is None:
        _records = {abs(r['id']): r for r in json.load(open(RECORDS))}
    return _records


def region_doors(game: Game, region: Region):
    """The region's doors, in ETAB order."""
    gm = region.gmap
    out = []
    for x, y, z, fl, oid in region.etab:
        oid = abs(oid)
        if not is_door(oid):
            continue
        rec = records().get(oid, {})
        state, size = rec.get('flags', 0), rec.get('charges', 0)
        bmp, cf, of, toggle = _frames(game, oid)
        d = Door(oid, x, y, z, bool(fl & 0x80), state, size, bmp, cf, of, toggle)
        d.cells = [c for c in _cells(x, y, size) if 0 <= c[0] < W and 0 <= c[1] < H]
        if d.cells and not toggle:
            # 6BB8:0FF8: opening re-blocks the first cell if the cell before it is free or the door is longer
            cx, cy = d.cells[0]
            px, py = (cx, cy - 1) if size >= 10 else (cx - 1, cy)
            before_free = 0 <= px < W and 0 <= py < H and not (gm[py * W + px] & GM_BLOCK)
            if before_free or len(d.cells) > 1:
                d.hinge = d.cells[0]
        out.append(d)
    placed = {d.oid for d in out}
    for d in out:
        o = other_leaf_number(d.oid)
        d.other = o if o in placed else None
    return out


def blit(game: Game, img, door: Door, closed: bool):
    """Draw the door's resting closed/open frame into a render_indexed() image (2048x1568 indices)."""
    fr, hx, hy = door.closed_frame if closed else door.open_frame
    try:
        f = dsimg.decode(game.objex.get('BMP ', door.bmp), fr)
    except (KeyError, IndexError):
        return
    _blit(img, W * T, H * T, f, door.x - hx, door.y - hy - door.z, mirror=door.mirror)


def frame_box(game: Game, door: Door, closed: bool):
    """(x0, y0, x1, y1) of the drawn closed/open frame in original pixels, or None."""
    fr, hx, hy = door.closed_frame if closed else door.open_frame
    try:
        f = dsimg.decode(game.objex.get('BMP ', door.bmp), fr)
    except (KeyError, IndexError):
        return None
    x, y = door.x - hx, door.y - hy - door.z
    return x, y, x + f.w, y + f.h


def groups(doors):
    """Doors grouped with their other leaf (one WED/ARE door per group), lowest oid first."""
    by, seen, out = {d.oid: d for d in doors}, set(), []
    for d in sorted(doors, key=lambda d: d.oid):
        if d.oid in seen:
            continue
        g = [d] + ([by[d.other]] if d.other in by and d.other not in seen else [])
        seen.update(x.oid for x in g)
        out.append(g)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--list', nargs='*', metavar='REGION', help='list doors (all regions if none given)')
    ap.add_argument('--game', default=os.path.join(os.path.dirname(DSPORT), 'Dark Sun'))
    a = ap.parse_args()
    if a.list is None:
        ap.print_help(); return
    g = Game(a.game)
    rids = [int(r, 16) for r in a.list] or sorted(g.region_files())
    total = 0
    for rid in rids:
        try:
            r = Region(g, rid)
        except Exception:
            continue
        ds = region_doors(g, r)
        if not ds:
            continue
        total += len(ds)
        print(f'region {rid:02X}: {len(ds)} doors')
        for d in ds:
            print(f'  {d.oid} at ({d.x},{d.y}) {d.flags_text()} cells {d.cells} hinge {d.hinge} '
                  f'bmp {d.bmp} closed {d.closed_frame} open {d.open_frame}'
                  + (' toggle' if d.toggle else '') + (f' leaf {d.other}' if d.other else '') + (' mirrored' if d.mirror else ''))
    print('doors:', total)


if __name__ == '__main__':
    main()
