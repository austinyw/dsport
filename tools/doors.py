"""DS1/DS2 doors per region: leaves, state, size, cells and the BMP frames for closed and open.

A door is an ETAB object whose OJFF number is 0x46A-0x49C or 0x803-0x898 (DSUN.EXE 6BB8:0B33; see
.okf/reference/dark-sun-data-formats.md "Doors"). Its RDFF item record holds the state (+0x0F, `flags`:
1 closed, 2 locked, 4 stuck, 8 secret) and the size (+0x0E, `charges`: 0-9 extra cells east, 10+ = n-10
extra cells south). SCMD slot 1 is closed, 2 opening (ends open), 3 closing; the last frame of each
sequence is the resting frame. "Toggle" doors (every slot starts at the same record, header byte 0x44 set,
e.g. the arena pen gate 2059) are worked with REQUEST 5 instead: slot 0 is their resting frame and the 0x44
sequence the toggled one; which of the two is closed is not in the data (2059: toggled = closed).

DS2: the same door test at DS2 DSUN.EXE file 0x6944E checks one range, 0x960-0xB85 (2400-2949; OBJEX has 44
door objects, 2400-2770, all named "Door"). The DS2 item record (23 bytes) keeps the size at +0x0E like DS1
(`charges`) but the state at +0x10 (`mirror`): file 0x691EA reads [bx+0x10] where DS1's matching code at
0x6290D reads [bx+0x0F]. Same bits: 0x691EA draws state & 3 as closed, and 0x69700 refuses an unforced open
while state & 0x0C (stuck/secret). DS2 doors carry 0, 1, 4 and 5 (31 of 52 are 5, closed and stuck: opened by
script only).

usage: doors.py --list [region hex ...]
"""
import argparse, json, os, struct, sys
from dataclasses import dataclass, field
sys.path.insert(0, os.path.dirname(__file__))
from region import Game, Region, W, H, T, GM_BLOCK, _blit
import dsimg
import scmd

import paths
RECORDS = os.path.join(paths.RECORDS, 'item_records.json')
CLOSED, LOCKED, STUCK, SECRET = 0x01, 0x02, 0x04, 0x08
# Lock difficulty for DS LOCKED (0x02) doors that are not STUCK/SECRET (0x0C, unpickable 100): pickable via GemRB's
# native PickLock (actor IE_LOCKPICKING >= LOCK_DIFF); all five pregen parties' thieves start at 30-50 Open Locks.
LOCK_DIFF = 25
# toggle doors whose toggled (0x44) frame is the closed one; the others rest closed in slot 0
TOGGLED_IS_CLOSED = {2059}


def is_door(game: Game, oid: int) -> bool:
    if game.ds2:
        return 0x960 <= oid <= 0xB85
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
    scenery: bool = False       # a toggled non-door object (is_toggle_scenery): hidden, blocks no cells
    used: bool = False          # scenery that DS also toggles when used (used_toggle_ids)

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
        # DS2 doors have no SCMD: their BMP holds the frames, closed first and open last (2 or 3 frames), as in
        # DS1's slot 1 / slot 2 sequences; drawn at the OJFF anchor (the hinge). Checked in game (ds2-door-frames,
        # scenario ds2_door): a door in a N-S wall is an edge-on pole closed and a panel swung into the room open
        n = dsimg.frame_count(game.objex.get('BMP ', bmp)) if game.ds2 else 1
        return bmp, (0, ax, ay), (max(n - 1, 0), ax, ay), False
    b = game.objex.get('SCMD', sc)
    starts, recs = scmd.parse(b)
    if len(set(starts[:4])) == 1 and b[0x44]:
        rest, toggled = _last(recs, starts[0], (ax, ay)), _last(recs, b[0x44], (ax, ay))
        if oid in TOGGLED_IS_CLOSED:
            return bmp, toggled, rest, True
        return bmp, rest, toggled, True
    return bmp, _last(recs, starts[1], (ax, ay)), _last(recs, starts[2], (ax, ay)), False


def _rest(recs, start, anchor):
    """Resting (frame, hx, hy) of a sequence: its last frame, or its first if it loops (an ambient animation,
    drawn still)."""
    seq = scmd.sequence(recs, start)
    i = start
    while 0 <= i < len(recs) and not recs[i][2] & 3:
        i += 1
    if seq and 0 <= i < len(recs) and recs[i][2] & 1:   # ends in a jump: a loop
        fr, _dl, _mir, hx, hy, _fl = seq[0]
        return (fr, hx, hy)
    return _last(recs, start, anchor)


_toggled = None


def toggled_ids(game: Game):
    """Object ids that scripts toggle with REQUEST(5, name(-N)) (literal objects only)."""
    global _toggled
    if _toggled is None:
        import re, gpl
        _toggled = set()
        for tag in ('GPL ', 'MAS '):
            for num in game.gpldata.types.get(tag, {}):
                try:
                    insts = gpl.disasm(game.gpldata, tag, num)
                except Exception:
                    continue
                for ins in insts:
                    if ins['op'] == 'REQUEST':
                        m = re.match(r'\s*5\s*,\s*name\(-(\d+)\)', ins['args'])
                        if m:
                            _toggled.add(int(m.group(1)))
        if game.ds2:
            _toggled |= _computed_toggles(game)
        from translate import toggles
        _toggled |= toggles.ids('ds2' if game.ds2 else 'ds1') | (set() if game.ds2 else DS1_SOCKETS)
    return _toggled


# DS1 GPL 83@0x006f / 0x015f: REQUEST 5 of NUMTONAME(lnum[0]), the socket (one per region) the gem goes into or leaves
DS1_SOCKETS = set(range(1341, 1347))


def _computed_toggles(game: Game):
    """DS2 scenery that a REQUEST 5 of a computed object (gname[7], gname[12], NUMTONAME ..) can mean: what the chunk
    names itself, and every object whose trigger runs that chunk. More than are toggled in the end; an object no
    script reaches just keeps its resting picture."""
    import re, gpl
    chunks, names, hosted = set(), {}, {}
    for tag in ('GPL ', 'MAS '):
        for num in game.gpldata.types.get(tag, {}):
            for ins in gpl.disasm(game.gpldata, tag, num):
                a = ins['args']
                ids = {int(n) for n in re.findall(r'name\(-(\d+)\)', a)}
                if tag == 'GPL ':
                    names.setdefault(num, set()).update(ids)
                    if ins['op'] == 'REQUEST' and re.match(r'\s*5\s*,', a) and not re.match(r'\s*5\s*,\s*name\(', a):
                        chunks.add(num)
                if ins['op'].startswith('CREATE_') and ids:
                    for n in re.findall(r'(?<![\w(\[-])(\d+)(?![\w\]])', a):
                        hosted.setdefault(int(n), set()).update(ids)
    out = set()
    for c in chunks:
        out |= names.get(c, set()) | hosted.get(c, set())
    return out


_creatures = None


def _is_creature(game: Game, oid: int) -> bool:
    """DS2: a creature number (below 1000), an object with a monster record or a walking sprite, or one kept as an
    actor (SLEEPERS): it is toggled as an actor (actors.build_toggled), not as a door."""
    global _creatures
    import sprites
    if _creatures is None:
        _creatures = {abs(m['rdff_id']) for m in json.load(open(os.path.join(paths.DS2_RECORDS, 'monsters.json'), encoding='utf-8'))}
        _creatures |= set().union(*SLEEPERS.values())
    return oid < 1000 or oid in _creatures or sprites.creature_scmd(game.objex, oid, True) is not None


_used = None


def used_toggle_ids(game: Game):
    """Non-door objects that toggle when used: DSUN.EXE Use (6BB8:0B56) toggles object flag 0x40 and plays the
    SCMD header byte 0x44 sequence, as REQUEST 5 does, when the object's IT1R item type has flag 1 (+0x0F),
    then runs its USE trigger. Only objects with a literal CREATE_USE_TRIGGER: a GemRB click reaches no other
    object (its info point is the use handler's). DS1 records only."""
    global _used
    if _used is None:
        import re, gpl, items
        _used = set()
        if game.ds2:
            return _used
        types = items.read_it1r(game.gpldata)
        flagged = {oid for oid, r in records(game).items() if not is_door(game, oid)
                   and 0 <= r.get('item_index', -1) < len(types) and types[r['item_index']].flags & 1}
        for tag in ('GPL ', 'MAS '):
            for num in game.gpldata.types.get(tag, {}):
                try:
                    insts = gpl.disasm(game.gpldata, tag, num)
                except Exception:
                    continue
                for ins in insts:
                    if ins['op'] == 'CREATE_USE_TRIGGER':
                        m = re.search(r'name\(-(\d+)', ins['args'])
                        if m and int(m.group(1)) in flagged:
                            _used.add(int(m.group(1)))
    return _used


def scenery_frames(game: Game, oid: int):
    """(bmp, rest frame, toggled frame) of a non-door object REQUEST 5 toggles (SCMD header byte 0x44 set), or
    None. DS shows slot 0 until the toggle sets object flag 0x40 and plays the 0x44 sequence. DS2's OJFF has no SCMD
    number (+14 is 0): SCMD n belongs to BMP n, and byte 0x44 is 0xFF without a toggle sequence."""
    if is_door(game, oid) or oid not in game.objex.types.get('OJFF', {}):
        return None
    oj = game.objex.get('OJFF', oid)
    ax, ay = struct.unpack_from('<hh', oj, 2)
    bmp, sc = struct.unpack_from('<Hh', oj, 12)
    if game.ds2:
        sc = bmp if bmp in game.objex.types.get('SCMD', {}) else 0
    if sc <= 0:
        return None
    b = game.objex.get('SCMD', sc)
    if b[0x44] in ((0, 0xFF) if game.ds2 else (0,)):
        return None
    starts, recs = scmd.parse(b)
    rest, toggled = _rest(recs, starts[0], (ax, ay)), _rest(recs, b[0x44], (ax, ay))
    return (bmp, rest, toggled) if rest != toggled else None


def is_toggle_scenery(game: Game, oid: int, region: Region | None = None) -> bool:
    """A toggled non-door object (by script or by use) that becomes a hidden toggle door (placed once in
    `region`, if given). DS2: placed any number of times, each copy its own door (copy_oid)."""
    if (oid not in toggled_ids(game) and oid not in used_toggle_ids(game)) or scenery_frames(game, oid) is None:
        return False
    if game.ds2 and _is_creature(game, oid):
        return False
    if game.ds2 and region is not None:
        import actors                       # hosted by an actor there: that one is toggled (actions, toggle_actor)
        if oid in actors.trigger_ids(game.gpldata, region.id):
            return False
    n = 1 if region is None else sum(1 for e in region.etab if abs(e[4]) == oid)
    return n > 0 if game.ds2 or oid in DS1_COPIES.get(region and region.id, ()) else n == 1


# DS1 region -> scenery placed several times there that a script toggles: GPL 104@0x0443 name(-1358), GPL 206@0x0576
DS1_COPIES = {0x2B: {1358}, 0x03: {1233}}


def copy_oid(oid: int, k: int) -> int:
    """The door id of copy `k` (0 = first, in ETAB order) of a toggled object: real ids end at 32767."""
    return oid + k * 32768


def copies_of(oid: int, door_oids):
    """The door ids of all copies of object `oid` among `door_oids`, in order."""
    return sorted(d for d in door_oids if d % 32768 == oid % 32768)


def _cells(x, y, size):
    cx, cy = x // 16, y // 16
    if size >= 10:
        return [(cx, cy + i) for i in range(size - 10 + 1)]
    return [(cx + i, cy) for i in range(size + 1)]


_records = {}


def records(game: Game):
    """Item records by object id: DS1's (RECORDS) or DS2's (paths.DS2_RECORDS)."""
    if game.ds2 not in _records:
        path = os.path.join(paths.DS2_RECORDS, 'item_records.json') if game.ds2 else RECORDS
        _records[game.ds2] = {abs(r['id']): r for r in json.load(open(path, encoding='utf-8'))}
    return _records[game.ds2]


# DS2 region 3F: the stones across the lava that GPL 189's switches (move triggers on the stones) take away and put
# back: object -> its middle cell (GPL 189@0x01c7). TELEPORT to region 255 = gone, CLONE = there again; the switch
# blocks or frees the stone's 3x3 cells with it. 9 of them lie there at the start (ETAB). In the port a stone is a
# hidden ARE door (open = the stone is there, closed = its cells are blocked) and an area animation (its picture)
# of the same name (rgn2area.add_slabs, actions.slab_actions; task ds2-range-object-vars).
SLABS = {0x3F: {5112: (21, 13), 5113: (19, 15), 5114: (16, 11), 5115: (10, 11), 5116: (5, 9), 5117: (13, 14),
                5118: (11, 16), 5119: (15, 16), 5120: (19, 19), 5121: (17, 21), 5122: (19, 23), 5123: (17, 25),
                5124: (13, 25), 5125: (15, 27), 5126: (22, 23), 5127: (27, 25), 5128: (20, 29), 5129: (27, 28),
                5130: (27, 31), 5131: (29, 33), 5132: (22, 27), 5133: (24, 21)}}


# DS2 cells that scripts make opaque or clear while they stay walls: MAS 67@0x0028/0x003a and GPL 15@0x02ed/0x02f6, the
# bars left and right of door 2505 in region 43. The GMAP blocks them and no REQUEST 11 frees them, so a cell door over
# impassable, see-through ground changes the sight alone (rgn2area.add_cell_doors). On ground one can walk on a
# GemRB door can not: DOOR_OPAQUE always comes with DOOR_IMPASSABLE (Door::UpdateDoor). region -> cells
SIGHT_ONLY = {0x43: {(34, 49), (36, 49)}}


def slab_name(oid: int) -> str:
    return f'SL{oid}'


# DS2 scenery with an info point that a script replaces by a creature on the same spot (actions._made_at_point), and
# whose old picture would show beside the new one's: left out of the map picture and drawn by an area animation
# picture_name(oid, k), which the script switches off (rgn2area.add_pictures). Region -> objects.
# The Sultan's treasure also disappears, one pile at a time (GPL 63@0x06ba).
TREASURE_PILES = range(3231, 3236)
PICTURES = {0x01: {1601}, 0x38: {1927, 1929}, 0x3B: {4420, *TREASURE_PILES}, 0x3C: {3204}, 0x42: {3312}}


def picture_name(oid: int, k: int = 0) -> str:
    return f'PC{copy_oid(oid, k)}'


def slab_cells(region_id: int, oid: int):
    """The 3x3 GMAP cells of a stone, top left first."""
    cx, cy = SLABS[region_id][oid]
    return [(cx + i, cy + j) for j in (-1, 0, 1) for i in (-1, 0, 1)]


# DS2 region 36: objects GPL 244 keeps as a still picture, id + 6000, while the party is in another room; on the way in
# it transforms each into its creature (`REQUEST(9, gname[8], lnum[4] - 6000)`, and GPL 244@0x0157 for 6550), on the
# way out back. They are actors for that (actors.candidates): a TRANSFORM of the picture baked into the map does nothing, so the mind
# flayers, Halla and the two halflings never appeared (task ds2-range-object-vars).
# The other regions' (task ds2-sleeping-objects-other-regions): Dariya and the zombies of 01 (GPL 30), the golems,
# earth drakes and slaves of 3A (GPL 93, 96, 139), the golems of 45 (GPL 326). Not here: 43's drake 6541 has a LOOK
# handler, so it is an actor already; no script names 3C's psurlon 6441, so it stays a picture.
SLEEPERS = {0x01: {6081, 6479, 6480}, 0x36: {6095, 6097, 6098, 6454, 6550}, 0x3A: {6260, 6540, 6541}, 0x45: {6540}}


def region_doors(game: Game, region: Region):
    """The region's doors, in ETAB order."""
    gm = region.gmap
    out = []
    for x, y, z, fl, oid in region.etab:
        oid = abs(oid)
        if not is_door(game, oid):
            continue
        rec = records(game).get(oid, {})
        state, size = rec.get('mirror' if game.ds2 else 'flags', 0), rec.get('charges', 0)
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
    # toggled scenery (levers, cages, ...): hidden toggle doors with no cells; closed = toggled (flag 0x40)
    seen = {}
    for x, y, z, fl, oid in region.etab:
        oid = abs(oid)
        if is_toggle_scenery(game, oid, region):
            bmp, rest, toggled = scenery_frames(game, oid)
            seen[oid] = seen.get(oid, -1) + 1
            out.append(Door(copy_oid(oid, seen[oid]), x, y, z, bool(fl & 0x80), 0, 0, bmp, toggled, rest, True, scenery=True,
                            used=oid in used_toggle_ids(game)))
    placed = {d.oid for d in out if not d.scenery}
    for d in out:
        o = other_leaf_number(d.oid)
        d.other = o if o in placed and not d.scenery else None
    # The cell before a one-cell leaf can be its other leaf's: closed or as its hinge it is blocked, so the leaf
    # itself gets no hinge, or the open door would stay shut (region 2C's healing chamber, 2137 and 2138)
    by_oid = {d.oid: d for d in out if not d.scenery}
    for d in out:
        o = by_oid.get(d.other)
        if o is not None and d.hinge and len(d.cells) == 1 and o.hinge == (
                (d.hinge[0], d.hinge[1] - 1) if d.size >= 10 else (d.hinge[0] - 1, d.hinge[1])):
            d.hinge = None
    return out


def blit(game: Game, img, door: Door, closed: bool):
    """Draw the door's resting closed/open frame into a render_indexed() image (2048x1568 indices)."""
    fr, hx, hy = door.closed_frame if closed else door.open_frame
    try:
        f = dsimg.decode_object(game.objex.get('BMP ', door.bmp), fr)
    except (KeyError, IndexError):
        return
    _blit(img, W * T, H * T, f, door.x - hx, door.y - hy - door.z, mirror=door.mirror)


def frame_box(game: Game, door: Door, closed: bool):
    """(x0, y0, x1, y1) of the drawn closed/open frame in original pixels, or None."""
    fr, hx, hy = door.closed_frame if closed else door.open_frame
    try:
        f = dsimg.decode_object(game.objex.get('BMP ', door.bmp), fr)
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
    ap.add_argument('--game', default=paths.DS1_DATA)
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
