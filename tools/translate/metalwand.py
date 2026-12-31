"""DS1's wand of metal detection 30120 (GPL 85, a USE handler of MAS 99; task ds1-metal-wand).

Walked instruction by instruction the handler has no IE form: the pack searches run over GETPARTY's members, the
objects near by are items lying on the ground (no actors), and the direction is arithmetic on two GETXY cells. So
the wand is written as one piece: this module gives the area blocks that measure where Player1, the user, stands
(`area_blocks`) and the one dialog of all regions (`write_dialog`: the menu, then the find). Its texts and lists
are GPL 85's own, read from the chunk by address.

Where the port departs from GPL 85, so that the wand says what is true (all are slips of its script):
- north and south are swapped there: it says "south" of an object above the user (0x02a8) while "west" is right;
- lnum[5] = 111 (0x0229) for 1/0: an object more to the north or south than to the side never got its "west"/"east";
- a steel object carried sets lflag[3], but the text tests lflag[7] (0x067c): it was never named;
- "Any" activates the wand (0x00a6, one charge) once per metal it tries: up to three charges a use, here one;
- a find 6 or 7 cells away passes the search (RANGE < 8) but not the direction's RANGE < 6 (0x0143, to the
  register gname[12], which nothing in the chunk sets): here every find has a direction.
"""
import math, os

import areaproj
from plain import dsrc
from translate import core as C

ITEM, CHUNK = 30120, 85
DIALOG = 'DSMETAL'
WHERE = 'MW30120'                # what lies near the user: 10 * the metal's number + the direction's, 0 nothing
REACH = 8                        # RANGE(gname[6], name(-X)) < 8, in DS cells
# In the order "Any" tries them (0x07b3): the metal, the addresses of its pack searches' SEARCH and of its RANGE
# tests, the text after the owner's name. Copper has no list: the wand never points to any (0x07ac).
METALS = (('Steel', (0x0598, 0x064c), (0x06a8, 0x0775), 0x069d),
          ('Gold', (0x037c, 0x03e8), (0x044c, 0x0478), 0x0439),
          ('Silver', (0x04e1, 0x04e1), (0x0547, 0x0547), 0x0532))
# (sign of x, sign of y) of the object seen from the user (y grows to the south) -> its number
DIRECTIONS = {d: i for i, d in enumerate(((0, 0), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0),
                                          (-1, -1)))}
WAY_NOTE = ('at the feet', 'N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')      # a comment in the BAF, by number
# Listed items a script lays on the ground at a fixed cell (GPL 17@0x0612, 165@0x06b0): {region: {item: cell}}.
# They lie in a pile that the party can empty; the others placed in a region are part of its picture.
LAID = {0x1C: {30018: (117, 17)}, 0x06: {2532: (26, 88)}}


def _ids(ch, span, call):
    """The object ids that the ACCUMs of `ch` within `span` name in their SEARCH / RANGE calls."""
    out = []

    def walk(x):
        if isinstance(x, tuple) and len(x) == 2 and x[0] == 'name' and isinstance(x[1], int):
            if abs(x[1]) not in out:
                out.append(abs(x[1]))
        elif isinstance(x, (tuple, list)):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            walk(list(x.values()))
        elif getattr(x, 'name', None) == call:
            walk(x.args); walk(x.extra)
    for i in ch.ins:
        if span[0] <= i.addr <= span[1] and i.name == 'ACCUM':
            walk(i.args)
    return out


def carried(ch):
    """{metal: the ids it finds in a pack}"""
    return {m: _ids(ch, pack, 'SEARCH') for m, pack, _near, _t in METALS}


def lying(ch):
    """{metal: the ids it finds on the ground}"""
    return {m: _ids(ch, near, 'RANGE') for m, _pack, near, _t in METALS}


def direction(dx, dy):
    """The compass direction of an object `dx`, `dy` cells from the user (GPL 85@0x0152): the shorter side only
    counts when it is more than 0, 1 or 2 cells, for a longer side of up to 2, up to 4 or more."""
    far = max(abs(dx), abs(dy))
    slack = 0 if abs(dx) == abs(dy) else (far > 2) + (far > 4)
    side = lambda v: 0 if abs(v) <= (0 if abs(v) == far else slack) else (1 if v > 0 else -1)
    return side(dx), side(dy)


def cells_by_direction(targets):
    """{direction: [(x0, x1, y0, y1)]} boxes of the user's cells within REACH of one of the `targets` (cells), by
    the direction of the nearest one."""
    at = {}
    for ty in sorted({y for _x, y in targets}):
        for tx in sorted({x for x, y in targets if y == ty}):
            for y in range(ty - REACH, ty + REACH + 1):
                for x in range(tx - REACH, tx + REACH + 1):
                    d = (tx - x) ** 2 + (ty - y) ** 2       # DS's distance is the integer root of it
                    if math.isqrt(d) < REACH and d < at.get((x, y), (REACH ** 2,))[0]:
                        at[(x, y)] = (d, direction(tx - x, ty - y))
    out = {}
    left = {c: v[1] for c, v in at.items()}
    while left:                                             # greedy: a run in the row, then the rows below it
        x0, y0 = min(left, key=lambda c: (c[1], c[0]))
        way, x1, y1 = left[(x0, y0)], x0, y0
        while left.get((x1 + 1, y0)) == way:
            x1 += 1
        while all(left.get((x, y1 + 1)) == way for x in range(x0, x1 + 1)):
            y1 += 1
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                del left[(x, y)]
        out.setdefault(way, []).append((x0, x1, y0, y1))
    return out


def targets(ch, area, rid, scale):
    """[(metal's number, cells, triggers that they still lie there)] of the listed objects in region `rid`."""
    out, geom = [], areaproj.of(area, scale)
    for n, (metal, ids) in enumerate(lying(ch).items(), 1):
        placed = {(x // C.CELL_PX, y // C.CELL_PX) for x, y, _z, _fl, o in area.region.etab if abs(o) in ids}
        if placed:
            out.append((n, placed, []))
        for oid, cell in LAID.get(rid, {}).items():
            if oid in ids:
                X, Y = geom.to_px(*(c * C.CELL_PX + C.CELL_PX // 2 for c in cell))
                pile = f'heap_{int(X) // 16}.{int(Y) // 12}'      # Map::GetPile's name for a pile at that spot
                out.append((n, {cell}, [f'Contains("{C.item_res(oid)}","{pile}")']))
    return out


def area_blocks(ch, area, rid, scale, var, start):
    """BAF for region `rid`: Use (`var`, MYAREA) sets WHERE to what lies near Player1 and runs the action `start`,
    which opens the dialog. The first block that holds takes the use."""
    out, geom = [], areaproj.of(area, scale)

    def block(note, trigs, value):
        out.append(f'// the wand of metal detection: {note}\nIF\n  Global("{var}","MYAREA",1)\n'
                   + ''.join(f'  {t}\n' for t in trigs)
                   + f'THEN\n  RESPONSE #100\n    SetGlobal("{var}","MYAREA",0)\n'
                     f'    SetGlobal("{WHERE}","GLOBAL",{value})\n    {start}\nEND\n')
    for n, cells, there in targets(ch, area, rid, scale):
        for way, boxes in sorted(cells_by_direction(cells).items(), key=lambda kv: DIRECTIONS[kv[0]]):
            rects = [r for b in boxes for r in C.cell_rects(geom, b)]
            tests = ['Exists(Player1[%d.%d.%d.%d])' % r for r in rects]
            if tests:
                block(f'{METALS[n - 1][0].lower()}, {WAY_NOTE[DIRECTIONS[way]]}', there
                      + ([f'OR({len(tests)})'] if len(tests) > 1 else []) + tests, 10 * n + DIRECTIONS[way])
    block('nothing near by', [], 0)
    return '\n'.join(out)


def states(ch):
    """The dialog's states (dsrc.write_d)."""
    said = {i.addr: i.args[1][1] for i in ch.ins if i.name == 'PRINT_STRING' and i.args[1][0] == 'str'}
    copied = {i.addr: i.args[1][1] for i in ch.ins if i.name == 'STRING_COPY' and i.args[1][0] == 'str'}
    menu = next(i for i in ch.ins if i.name == 'MENU')
    glows = said[0x00c8]
    uses, charges = C.field86_name(ITEM), C.ITEM_CHARGES[ITEM]        # the counter holds the charges used
    lit, spend = f'GlobalLT("{uses}","GLOBAL",{charges})', f'IncrementGlobal("{uses}","GLOBAL",1)'
    pack = {m: [C.item_res(o) for o in ids if C.item_res(o)] for m, ids in carried(ch).items()}
    ends = {}                                                           # label -> text

    def any_of(tests):
        return ([f'OR({len(tests)})'] if len(tests) > 1 else []) + tests

    def finds(metals):
        """[(triggers, actions, label)], one of which holds: the finds of `metals` in their order, or nothing."""
        out, before = [], []
        for n, (metal, _p, _n, tail) in enumerate(METALS, 1):
            if metal not in metals:
                continue
            others = list(before)
            for p in C.PARTY_SLOTS:
                label = f'{metal.lower()}{p}'
                ends[label] = glows + said[0x0421] + f'<{C.PARTY_NAME_TOKEN}{p}>' + said[tail]
                out.append((others + any_of([f'HasItem("{r}",Player{p})' for r in pack[metal]]),
                            [f'SetTokenObject("{C.PARTY_NAME_TOKEN}{p}",Player{p})', dsrc.BREAK], label))
                others = others + [f'!HasItem("{r}",Player{p})' for r in pack[metal]]
            # Inventory Use records the closest live pile per metal (1 + direction, zero for none).
            pile = f'MWPILE{n}'
            for (x, y), k in DIRECTIONS.items():
                label = f'way{k}'
                name = {-1: copied[0x02cc], 1: copied[0x02b4], 0: ''}[y] + \
                    {-1: copied[0x0286], 1: copied[0x029d], 0: ''}[x]
                ends[label] = glows + (said[0x030d] + name + said[0x0345] if name else said[0x02e2])
                out.append((others + [f'Global("{pile}","GLOBAL",{1 + k})'], [], label))
                out.append((others + [f'Global("{pile}","GLOBAL",0)',
                                      f'Global("{WHERE}","GLOBAL",{10 * n + k})'], [], label))
            before = others + [f'Global("{pile}","GLOBAL",0)', 'OR(2)', f'GlobalLT("{WHERE}","GLOBAL",{10 * n})',
                               f'GlobalGT("{WHERE}","GLOBAL",{10 * n + 9})']
        ends['nothing'] = glows + said[0x0112]
        return out + [(before, [], 'nothing')]
    # (the name's token is set at once, before the find's text expands; BreakInstants: the charge goes after it)
    trans = []
    names = [m[0] for m in METALS]
    for (_s, reply), _addr, _cond in menu.extra['entries']:
        if reply == menu.extra['entries'][-1][0][1]:                    # "None for now."
            trans.append({'reply': reply, 'next': None})
            continue
        for trigs, acts, label in finds(names if reply == 'Any' else [reply]):
            trans.append({'trigger': [lit] + trigs, 'reply': reply, 'actions': acts + [spend], 'next': label})
        trans.append({'trigger': ['!' + lit], 'reply': reply, 'next': 'dead'})
    ends['dead'] = said[0x00e6]
    out = [{'label': 's0', 'trigger': ['True()'], 'text': said[0x0008].rstrip() + '\n' + menu.args[0][1], 'trans': trans}]
    return out + [{'label': k, 'text': v.rstrip(), 'trans': [{'next': None}]} for k, v in ends.items()]


def write_dialog(ctx, src_dir):
    """<src>/dlg/DSMETAL.d, once; it is no result of a GPL walk, so it only enters ctx.dialogs."""
    # Reuse GPL's lists and the placed-item compass for piles at arbitrary search-map squares.
    path = os.path.join(src_dir, 'bin', 'override', 'dsmetal.2da')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='ascii', newline='\n') as f:
        f.write('2DA V1.0\n0\n    VALUE\n')
        for metal, ids in lying(ctx.chunk(CHUNK)).items():
            f.write(metal + ' ' + ','.join(filter(None, map(C.item_res, ids))) + '\n')
        offsets = range(1 - REACH, REACH)
        for d, y, x in sorted((x*x + y*y, y, x) for y in offsets for x in offsets):
            if d < REACH ** 2:
                f.write(f'{x}.{y} {1 + DIRECTIONS[direction(x, y)]}\n')
    text = dsrc.write_d(DIALOG, states(ctx.chunk(CHUNK)), ctx.tra,
                        f'{DIALOG}: the wand of metal detection {ITEM}, GPL {CHUNK} (translate/metalwand.py)')
    os.makedirs(os.path.join(src_dir, 'dlg'), exist_ok=True)
    with open(os.path.join(src_dir, 'dlg', DIALOG + '.d'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    if DIALOG not in ctx.dialogs:
        ctx.dialogs.append(DIALOG)
