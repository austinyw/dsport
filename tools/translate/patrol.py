"""DS2 region 1's soldier patrol, GPL 45@0x07cb, as a few blocks per soldier (task ds2-encounter-spawner-gpl45).

GPL 45@0x0aa8 CLONEs a leader and 1-4 escorts at one end of the road and gives them this no-orders handler: field 33
of the leader holds its waypoint (0-9) and its direction (bit 16: from the east end, waypoint 9, to the west end). The
handler steps the waypoint past the leader's x and walks there; beyond the road's end the group goes to storage and
gflag[67] / gbignum[6] let the next group come. Field 33 has no IE equivalent, so the plain walk of the handler gives
27 TODOs and no step. The next waypoint follows from the direction and the leader's x alone, so only the direction is
kept: DSPATROL = 1 west, 0 east, 2 the group is leaving. SET_FIELD 33 at the spawn writes it (actions.ds2_request).

The escorts have FOLLOW orders, so only the leader walks by itself. A waypoint counts as reached one cell before it:
a leader stopped next to an occupied cell would else be sent to the same point for ever.
"""
import gplir
from translate import actions as A, core as C

CHUNK, HANDLER, WAYPOINTS = A.PATROL_CHUNK, 0x07cb, 0x08b9
PATROL, EAST, WEST, LEAVE = A.PATROL_VAR, A.PATROL_EAST, A.PATROL_WEST, A.PATROL_LEAVE
NEAR = 1                            # cells before a waypoint where it counts as reached


def is_patrol(ctx, chunk, off):
    return getattr(ctx, 'game', 'ds1') == 'ds2' and (chunk, off) == (CHUNK, HANDLER)


def waypoints(g, ft):
    """[(x, y)] in DS cells: the COMPARE(lnum[14]) table at 0x08b9."""
    ch = gplir.Chunk(g, 'GPL ', CHUNK, ft)
    out, k = [], ch.index(WAYPOINTS)
    while ch.ins[k].name != 'LOCAL_RET':
        ins = ch.ins[k]
        if ins.name == 'IFCOMPARE':
            out.append([])
        elif ins.name == 'SET':
            out[-1].append(C.unwrap(ins.args[1])[1])
        k += 1
    return [tuple(p) for p in out]


def legs(points, heading):
    """[((first x, last x), waypoint or None)]: where a leader standing in those columns goes (None: off the road)."""
    xs = [x for x, _y in points]
    if heading == WEST:
        out = [((None, xs[0] + NEAR), None)]
        out += [((x + NEAR + 1, xs[i + 1] + NEAR if i + 1 < len(xs) else None), i) for i, x in enumerate(xs)]
    else:
        out = [((xs[-1] - NEAR, None), None)]
        out += [((xs[i - 1] - NEAR if i else None, x - NEAR - 1), i) for i, x in enumerate(xs)]
    return out


def patrol_blocks(ctx, rid, area, oid, handler):
    """The handler's blocks in DS<oid>'s script: [(order, BAF)]. `handler`: the trigger line of its registration."""
    import areaproj
    from translate import bafbuild as B
    geom = areaproj.of(area, ctx.scale)
    here = f'AreaCheckObject("{area.name}",Myself)'
    gone = (f'\n// GPL {CHUNK}@{HANDLER:#06x}: the patrol left the road, its soldiers go\n'
            f'IF\n  {handler}\n  Global("{PATROL}","GLOBAL",{LEAVE})\n  {here}\n  CombatCounter(0)\n'
            '  !Allegiance(Myself,ENEMY)\nTHEN\n  RESPONSE #100\n    DestroySelf()\nEND\n')
    # the end of 0x07cb: GPL 45@0x0d23 finds nobody left, so the next group may come after its wait
    leave = [f'SetGlobal("{PATROL}","GLOBAL",{LEAVE})', f'SetGlobal("{C.var_name("gflag", 67, CHUNK)}","GLOBAL",0)']
    leave += C.clock_set(('var', 'gbignum', 6), C.CLOCK, {}, CHUNK, ctx.clock) or []
    points, paths = waypoints(ctx.g, ctx.ft), []
    for heading in (WEST, EAST):
        for (lo, hi), i in legs(points, heading):
            f = C.in_boxes('Myself', [[lo, hi, None, None]], geom)
            if i is None:
                acts = list(leave)
            else:
                _name, px, py = ctx.point(rid, *points[i])
                acts = [C.order_set(oid, 'GOXY'), f'MoveToPoint([{px}.{py}])']
            paths.append((C.simplify(('and', [('lit', f'Global("{PATROL}","GLOBAL",{heading})'), f])), acts))
    guard = [handler, here, 'ActionListEmpty()', 'CombatCounter(0)', '!Allegiance(Myself,ENEMY)',
             f'!Global("{C.order_var(oid)}","GLOBAL",{C.ORDER_KIND["FOLLOW"]})']
    text = B.blocks_baf(paths, guard, (), f'NOORDERS handler of object {oid}: GPL {CHUNK}@{HANDLER:#06x}, the '
                                          'soldiers\' patrol (tools/translate/patrol.py)')
    return [(-6, gone), (B.DISPATCH_ORDER.index('N'), text)]
