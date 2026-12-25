"""Can an object be on a region's map at all? (task gpl-sites-ds2-requests)

The master scripts register triggers for objects the shipped game never puts there (leftovers of cut scenes and of
other versions of a map: DS2's region 3A arms ATTACK on 1340-1342, whose ids occur nowhere else). Such a handler
cannot run in Dark Sun either. An object is on a map when the region's ETAB places it, or when a script makes it
(CLONE, TRANSFORM, a new id) or brings it (TELEPORT to a cell). `makers` finds every statement
of the whole game that could, a number that a script may turn into the object's name included.
"""
import collections
import os

import gplir
from translate import core as C

# statement -> its arguments that name what it puts on the map or stores (None: any); REQUEST by code: TRANSFORM's new
# object, PLACE_OBJECT's object, SET_FIELD's value (field 0 = the id)
MAKERS = {'CLONE': (0,), 'SET': None, 'SETRECORD': None, 'TELEPORT': (0,), 'NAMETONUM': None}
NUMBERS = ('SET', 'SETRECORD', 'NUMTONAME')          # a number that becomes a name is stored first, or named on the spot
MAKER_REQUESTS = {9: (2,), 17: (1,), 49: (3,)}


# A creature that takes another id keeps its name in the port when many copies take it (core.ALIAS): new id -> old id.
# DS1 GPL 104@0x0838 renames the psurlons 237 to 270; MAS 43 arms ATTACK with one handler for both.
SAME_CREATURE = {('ds1', 270): 237}
# (game, region, object): objects `makers` cannot rule out by itself, read by hand.
# 94 is placed in the storage region only; its one TELEPORT (GPL 244@0x0650) moves it out of region 36 when RANGE finds
#   it there, and the numbers 94 in GPL 137, 197 and 244 are cells. No script brings it to any map.
# 5890 is what GPL 265@0x000f makes of a dead 360; that handler is armed (MAS 57, GPL 288) for 274-276, 359, 500 and
#   5900-5909, never for 360.
NEVER = {('ds2', 0x36, 94), ('ds2', 0x39, 5890)}


def _walk(x, seen):
    """(names, numbers) in an expression; nested calls are passed to `seen` as statements of their own."""
    if hasattr(x, 'args'):
        seen(x)
    elif isinstance(x, (tuple, list)):
        for y in x:
            yield from _walk(y, seen)
        if len(x) == 2 and x[0] in ('name', 'num') and isinstance(x[1], int):
            yield x[0], abs(x[1])


def _scan(ctx):
    named, numbers = collections.defaultdict(list), collections.defaultdict(list)
    for kind in ('GPL ', 'MAS '):
        for c in sorted(ctx.g.types.get(kind, {})):
            ch = ctx.chunk(c) if kind == 'GPL ' else gplir.Chunk(ctx.g, kind, c, ctx.ft)
            nums, dynamic = [], False
            work = list(ch.ins)
            while work:
                ins = work.pop()
                dynamic = dynamic or ins.name == 'NUMTONAME'
                which = MAKERS.get(ins.name, ())
                if ins.name == 'REQUEST':
                    which = MAKER_REQUESTS.get(C.static(ins.args[0], {}, c), ())
                elif ins.name == 'TELEPORT' and C.static(ins.args[1], {}, c) == 255:
                    which = ()                                     # sent away, off every map
                for i, arg in enumerate(ins.args):
                    for t, v in _walk(arg, work.append):
                        if t == 'num':
                            if ins.name in NUMBERS:
                                nums.append((v, ins.addr))
                        elif which is None or i in which:
                            named[v].append((kind.strip(), c, ins.addr, ins.name))
            if dynamic:
                for v, a in nums:
                    numbers[v].append((kind.strip(), c, a, 'number'))
    return named, numbers


def makers(ctx, oid):
    """[(GPL or MAS, chunk, address, statement)] that may put object `oid` on a map; [] = nothing in the game does."""
    got = getattr(ctx, '_presence', None)
    if got is None:
        got = ctx._presence = _scan(ctx)
    return got[0].get(oid, []) + got[1].get(oid, [])


def absent(ctx, rid, oid):
    """True when object `oid` is never on region `rid`'s map: not placed there and made by no script."""
    if (C.GAME, rid, oid) in NEVER:
        return True
    if C.item_res(oid) is not None:                      # an item: the party can lay one down
        return False
    from region import Game, Region
    placed = getattr(ctx, '_presence_etab', None)
    if placed is None:
        placed = ctx._presence_etab = {}
    if rid not in placed:
        placed[rid] = {abs(e[4]) for e in Region(Game(os.path.dirname(ctx.g.path)), rid).etab}
    return oid not in placed[rid] and not makers(ctx, oid)
