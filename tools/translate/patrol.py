"""DS2 region 1's soldier patrol, GPL 45@0x07cb, as a few blocks per soldier (task ds2-encounter-spawner-gpl45).

GPL 45@0x0aa8 CLONEs a leader and 1-4 escorts at one end of the road and gives them this no-orders handler: field 33
of the leader holds its waypoint (0-9) and its direction (bit 16: from the east end, waypoint 9, to the west end). The
handler steps the waypoint past the leader's x and walks there; beyond the road's end the group goes to storage and
gflag[67] / gbignum[6] let the next group come. Field 33 has no IE equivalent, so the plain walk of the handler gives
27 TODOs and no step. The next waypoint follows from the direction and the leader's x alone, so only the direction is
kept: DSPATROL = 1 west, 0 east, 2 the group is leaving. SET_FIELD 33 at the spawn writes it (actions.ds2_request).

The escorts have FOLLOW orders, so only the leader walks by itself. A waypoint counts as reached one cell before it:
a leader stopped next to an occupied cell would else be sent to the same point for ever.

Also the readers of the group's ids, gnum[31] (leader) and gnum[12] (escort), task ds2-road-group-gnum-readers:
- a soldier's own handler knows them (`group_ids`): only one group is on the road, so they are its own and its mates';
- GPL 45@0x0d23 (is anybody left?) is `gone_formula`, over GN031's few values, counting every copy that came, left and died (DSGO<oid>);
- GPL 29@0x0658 (a dead leader's escort takes the walk over) is `promote`: the escorts stop following, and each walks
  the road by the handler it has anyway.
"""
import gplir
from translate import actions as A, core as C

CHUNK, HANDLER, WAYPOINTS = A.PATROL_CHUNK, 0x07cb, 0x08b9
PATROL, EAST, WEST, LEAVE = A.PATROL_VAR, A.PATROL_EAST, A.PATROL_WEST, A.PATROL_LEAVE
NEAR = 1                            # cells before a waypoint where it counts as reached
GROUPS = {131: 132, 133: 134, 135: 136, 137: 138}      # leader -> escort (GPL 45@0x0aa8's NAMETONUMs)
LEADER, ESCORT = ('var', 'gnum', 31), ('var', 'gnum', 12)
EAST_END_X = 125                    # lnum[17] of a group that starts at the east end (GPL 45@0x0b61)
SPAWN = 0x0b79                      # GPL 45: the CLONE of the picked leader, lnum[15]
CLONES = {SPAWN: 15, 0x0be2: 16}    # CLONE address -> the lnum that holds its object
TALK_131 = 43                       # GPL 43: the talk of 131 and 132 only, which calls the ATTACK handler
ATTACKED, HEIR, HEIR_END = 29, 0x0658, 0x06b2           # GPL 29's ATTACK handler: the dead leader's field 33 ... ENDIF
GONE_VARS = (('var', 'lnum', 21), ('var', 'lnum', 22))  # GPL 45@0x0d23: RANGE to leader and escort
# a soldier walks on while neutral, or hostile but never in sight of the party (DSCOMBAT's DSFOUGHT; one that saw a PC
# pursues the party instead)
CALM = ['OR(2)', '!Allegiance(Myself,ENEMY)', 'Global("DSFOUGHT","LOCALS",0)']


PASSING = 'DSPASS'                  # LOCAL of a soldier: it walks through others (passage_blocks)
SPOT = 'DSSPOT'                     # LOCAL of an escort: its lane, 1-4 on the way east, 5-8 west
NEXT = 'DSNEXT'                     # GLOBAL: the lane of the next escort, 0-3
# px from the leader, on the way east (mirrored west): a row abreast 50 px behind it, 32 px apart across the road, which
# runs about (0.8, 0.6)
LANES = ((-50, -17), (-30, -43), (-69, 8), (-11, -68))


def passage_blocks(oid):
    """A neutral soldier walks through the others, a hostile one is solid. The copies come at one cell and crowd round
    their leader, and GemRB NPCs whose circles overlap block each other's every step, some for good
    (Movable::DoStep); NPCBUMP does not free two that both walk. Stat 75 DONOTJUMP = 2 (UNHINDERED) skips that test, 190
    NPCBUMP lets the path search ignore actors when they stand all round. A jump to its own place, once the stat
    holds, takes the soldier's own mark off the search map, and moves one that turns solid to a free cell."""
    def block(tests, on, why):
        return (f'\n// soldier {oid}: {why}\nIF\n' + ''.join(f'  {t}\n' for t in tests)
                + f'THEN\n  RESPONSE #100\n    SetGlobal("{PASSING}","LOCALS",{on})\n    ChangeStat(Myself,190,{on},FALSE)\n'
                f'    ChangeStat(Myself,75,{2 * on},FALSE)\n    SmallWait(2)\n'
                '    SaveObjectLocation("LOCALSDSHERE","",Myself)\n    MoveToSavedLocation("DSHERE","LOCALS")\nEND\n')
    return (block(['!Allegiance(Myself,ENEMY)', f'!Global("{PASSING}","LOCALS",1)', 'ActionListEmpty()'], 1,
                  'walks through its mates')
            + block(['Allegiance(Myself,ENEMY)', f'Global("{PASSING}","LOCALS",1)'], 0, 'hostile, solid again'))


def lane_blocks(oid):
    """A new escort takes the next lane behind its leader. A group has at most four escorts, so each has its own."""
    out = f'\n// FOLLOW: escort {oid} just came: its lane behind the leader\n'
    for k in range(2 * len(LANES)):
        way, n = divmod(k, len(LANES))
        out += (f'IF\n  Global("{SPOT}","LOCALS",0)\n  Global("{NEXT}","GLOBAL",{n})\n'
                f'  {"" if way else "!"}Global("{PATROL}","GLOBAL",{WEST})\nTHEN\n  RESPONSE #100\n'
                f'    SetGlobal("{SPOT}","LOCALS",{k + 1})\n    SetGlobal("{NEXT}","GLOBAL",{(n + 1) % len(LANES)})\nEND\n')
    return out


def escort_walks(tgt):
    """(trigger, action) of an escort's FOLLOW walk (bafbuild.follow_blocks) to the leader `tgt`, one per lane.
    A path search to a point some creature covers floods the area (1.3 s and more), and GemRB searches again for the
    exact point every tick a walker touches another one (gemrb-facts, "Why does a walking crowd search again"). So
    nobody may stand on or cross an escort's point: not the leader's own cell, not a point another escort shares, and
    none ahead of the leader, which an escort of the same speed never reaches. In a row behind the leader each walks
    its own lane."""
    return [(f'  Global("{SPOT}","LOCALS",{k + 1})\n', f'MoveToObjectOffset({tgt},[{x}.{y}])')
            for k, (x, y) in enumerate(LANES + tuple((-x, -y) for x, y in LANES))]


def group_of(oid):
    """(leader, escort) of the group soldier `oid` belongs to, else None."""
    return next(((a, b) for a, b in GROUPS.items() if oid in (a, b)), None)


def group_ids(game, key, oid):
    """Static values for the handler `key` of soldier `oid`: {gnum[31]: leader, gnum[12]: escort} or {}."""
    g = group_of(oid) if game == 'ds2' and key == ('GPL ', ATTACKED) else None
    return {C.var_key(LEADER, None): g[0], C.var_key(ESCORT, None): g[1]} if g else {}


def promote(oid):
    """GPL 29@0x0658-0x06b1 for the dying soldier `oid`: only a leader has a walk to hand over (field 33 > 0). DS makes
    the nearest escort the leader the others follow; here every escort (they share DS<escort>) walks by itself."""
    return [C.order_set(GROUPS[oid], 'GOXY')] if oid in GROUPS else []


def fresh_group(env):
    """Before the CLONEs of a new group: the last group of these ids may have turned hostile, and its AL/FS<oid> would
    turn the new copies too (bafbuild.allegiance_blocks). In DS a clone has its record's allegiance."""
    g = group_of(C.name_value(C.static(('var', 'lnum', 15), env, CHUNK)))
    if not g:
        return []
    west = C.static(('var', 'lnum', 17), env, CHUNK) == EAST_END_X      # the last group may have left DSPATROL at LEAVE
    return [f'SetGlobal("{v(o)}","GLOBAL",0)' for o in g for v in (A.allegiance_var, A.faction_var)] + \
        [f'SetGlobal("{PATROL}","GLOBAL",{WEST if west else EAST})']


def gone_set(tgt, chunk):
    """SET lnum[21|22] = RANGE(gname[12], NUMTONAME(gnum[31|12])): read by gone_formula only."""
    return C.GAME == 'ds2' and chunk == CHUNK and tuple(tgt[:3]) in GONE_VARS


def count_var(oid):
    """GLOBAL: how many of soldier `oid` came (counted at the CLONE) less those that left the road. GemRB counts the
    dead (SPRITE_IS_DEAD<name>), so more here than there = one lives. A name finds only the newest copy, maybe a
    corpse, and a count kept by the soldiers' own Die() blocks (alive_blocks) lost some deaths."""
    return f'DSGO{oid}'


def count_new(addr, env):
    """At the CLONEs of leader and escort (GPL 45@0x0b79, 0x0be2): one more came."""
    if addr not in CLONES:
        return []
    oid = C.name_value(C.static(('var', 'lnum', CLONES[addr]), env, CHUNK))
    return [f'IncrementGlobal("{count_var(oid)}","GLOBAL",1)'] if group_of(oid) else []


def gone_formula(e, env, chunk):
    """GPL 45@0x0d3d `(lnum[21] + lnum[22]) > 1800`: neither leader nor escort is in the area (999 each), else None (not
    that test). One case per group GN031 names; 0 (no group yet) is gone. A soldier's own handler asks for its group."""
    if C.GAME != 'ds2' or chunk != CHUNK or e[0] != 'bin' or len(e[1]) != 3 or e[1][1] != '>':
        return None
    s = C.unwrap(e[1][0])
    if s[0] != 'bin' or len(s[1]) != 3 or s[1][1] != '+' or \
            tuple(tuple(C.unwrap(x)[:3]) for x in (s[1][0], s[1][2])) != GONE_VARS:
        return None

    def alive(oid):
        return ('lit', f'GlobalsGT("{count_var(oid)}","SPRITE_IS_DEAD{C.obj_script_name(oid)}")')
    own = group_of((env.get('_owner') or (None,))[0])
    if own:
        return C.simplify(('not', ('or', [alive(o) for o in own])))
    gn = C.var_name('gnum', 31, CHUNK)
    pos, neg = [], [('not', ('lit', f'Global("{gn}","GLOBAL",0)'))]
    for a, b in GROUPS.items():
        other = ('not', ('lit', f'Global("{gn}","GLOBAL",{a})'))
        some = ('or', [alive(a), alive(b)])
        pos.append(('or', [other, ('not', some)]))
        neg.append(('or', [other, some]))
    return C.exclusive_cases(('and', pos), ('and', neg))


def leave_counted(oid, text):
    """Soldier `oid`'s script text with its DestroySelf (it leaves alive) taking it off the count first."""
    return text.replace('    DestroySelf()\n',
                        f'    IncrementGlobal("{count_var(oid)}","GLOBAL",-1)\n    DestroySelf()\n')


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


def patrol_blocks(ctx, rid, area, oid, handler, blocks_baf, order):
    """The handler's blocks in DS<oid>'s script: [(order, BAF)]. `handler`: the trigger line of its registration.
    `blocks_baf`, `order`: bafbuild's writer and its place for a NOORDERS handler. They are passed in: dialogs use this
    module too, and an import of bafbuild here would throw the dialog cache away at every change of a script."""
    import areaproj
    geom = areaproj.of(area, ctx.scale)
    here = f'AreaCheckObject("{area.name}",Myself)'
    gone = (f'\n// GPL {CHUNK}@{HANDLER:#06x}: the patrol left the road, its soldiers go\n'
            f'IF\n  {handler}\n  Global("{PATROL}","GLOBAL",{LEAVE})\n  {here}\n  CombatCounter(0)\n'
            + ''.join(f'  {t}\n' for t in CALM) + 'THEN\n  RESPONSE #100\n    DestroySelf()\nEND\n')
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
    guard = [handler, here, 'ActionListEmpty()', 'CombatCounter(0)', *CALM,
             f'!Global("{C.order_var(oid)}","GLOBAL",{C.ORDER_KIND["FOLLOW"]})']
    text = blocks_baf(paths, guard, (), f'NOORDERS handler of object {oid}: GPL {CHUNK}@{HANDLER:#06x}, the '
                                        'soldiers\' patrol (tools/translate/patrol.py)')
    return [(-6, gone), (order, text)]
