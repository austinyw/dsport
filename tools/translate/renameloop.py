"""`WHILE RANGE(gname[6], name(-A)) < r { CLEAR_LOS(gname[8]); gname[8].72 = name(-B) }` (task gpl-sites-r3-objects).

Each pass takes the nearest A left, gives it the id B, and so out of the test: every A within r cells of the creature
that saw or was hurt becomes a B, and the orders to B behind the loop go to all of them. Names are fixed in the port, so
the loop is one Python call (DSExpr._each) that gives those copies the orders. `ORDERS` has what the code behind each
loop orders B to do; the creature itself is renamed before the loop and gets them from that code.
"""
import areaproj
import gplir
import objid
from translate import core as C
from translate import runtime as R

ATTACK = 'ActionOverride([@],Attack(Player1))'
NEUTRAL = 128
# (chunk, address of the WHILE) -> (A, B, r, [(condition, orders)]). A condition is expression text; {me} the creature's
# place, {geo} the region's geometry
FAR = 'land(ge(near(of({me}),of({p1358}),0,{geo}),15),ge(near(of({me}),of({p1359}),0,{geo}),15))'
SITES = {
    (100, 0x08c6): (173, 268, 15, [('1', [ATTACK])]),                       # 100@0x08a8 HUNT(name(-268))
    # 104@0x0825: HUNT(name(-270)) unless lflag[0]; the dialog's loop, run by any copy's script: from the speaker's place
    # They are 270 either way: the statue's handler 104@0x04a0 calls them later (LATER)
    (104, 0x083e): (237, 270, 15, [('1', []), ('eq(g(L104F00),0)', [ATTACK])]),
    # 104@0x08cf-0x0940: neutral with 1358 or 1359 within 15 cells of the hurt one, else HUNT
    (104, 0x08a5): (237, 270, 15, [(FAR, [ATTACK]), (f'not({FAR})', [f'ChangeEnemyAlly([@],{NEUTRAL})'])]),
    # 200@0x06d3-0x06e4: hostile, mind 2, HUNT; 276 is a real rename (core.RENAMED_IDS), so it comes last
    (200, 0x06c1): (150, 276, 20, [('1', ['ChangeEnemyAlly([@],255)', 'ForceAIScript("DSCOMBAT",[@],7)', ATTACK,
                                          'ForceAIScript("DS276",[@],2)', 'SetScriptName([@],"DS276")'])]),
    # 47@0x0202-0x0213, 47@0x01e1 HUNT(name(-143)): the zombies of the bridge, from the place of the one that saw the party
    (47, 0x01ec): (266, 143, 10, [('1', ['ChangeEnemyAlly([@],255)', ATTACK])]),
    # 14@0x0702-0x071f, a dialog's loop: from the 55 nearest to the party (14@0x06c3) on to the next within 20 cells
    (14, 0x06f8): (55, 261, 20, [('1', ['ChangeEnemyAlly([@],255)', 'ForceAIScript("DSCOMBAT",[@],7)', ATTACK])]),
}
# DS2: 96@0x0dce makes each body 5152 within 15 cells a 5154, and 0x0dda stores all of those away before the next scene
DS2_SITES = {(96, 0x0dcb): (5152, None, 15, [('1', ['ActionOverride([@],DestroySelf())'])])}
SPEAKER = {(104, 0x083e), (47, 0x01ec)}
CHAIN = {(14, 0x06f8)}          # RANGE(gname[8], name(-A)): each pass measures from the one it found; the first from Player1
# loops whose code behind them is in blocks of its own, which no longer know the creature's new name: it gets the orders here
WITH_IT = SPEAKER | CHAIN | {(104, 0x08a5)}
# What the code around a WITH_IT loop does to the group, which the loop's own call has done: (chunk, address) -> its actions.
# As orders to an alias of 237 they reached every psurlon of the region (task rename-loop-nearby-copies).
BEHIND = {
    (104, 0x0819): [],                                          # gname[6] itself: 0 cells from its own place
    (104, 0x082e): [C.order_set(270, 'HUNT')],
}
# Orders to the group from a script that has not made it: (chunk, address) -> (old id, new id, orders to who wears it)
LATER = {
    (104, 0x050f): (237, 270, ['ChangeEnemyAlly([@],255)', ATTACK]),   # with 0x0505, REQUEST(18, name(-270), 2, 0)
}
# GPL 10@0x00f0: the loop goes from copy to copy of 55, each within 30 cells of the last. The eight just made stand at (50, 80)
# and (33, 90), 20 cells apart, the ones of 10@0x049e at (40, 74): it reaches them all, ten at most. Each becomes
# a 261, hunts, and gets the NOORDERS handler 74@0x0064, which the port registers for all copies at once.
WHOLE = {(10, 0x00f0): (55, 261, 10, 0x010f)}
# DS2 GPL 5@0x0019, a Draxan of region 43 sees the party: `lnum[0]` = 200 .. 212, and while RANGE(gname[12], one of that id)
# < 25 it becomes gname[12], hostile, a 188 (so the next pass finds the next one) and hunts. The alarm goes from one to the
# next, each measured from the last (task gap-assign-request-gname-range). (chunk, WHILE) -> (ids, cells, what each is ordered)
DRAXANS = range(200, 213)
ALARMS = {(5, 0x0019): (DRAXANS, 25, ['ChangeEnemyAlly([@],255)', 'ChangeSpecifics([@],7)',
                                    f'ApplySpellRES("{objid.stamp(188)}",[@])', ATTACK])}
SHARED = 3         # copies of one id made by scripts (all named DS<id>) that an alarm looks at
CLONES = 8         # GPL 10@0x00c7/0x00d5 make 6 and 2 of 55 in front of that loop


def chain_first(chunk, addr):
    """GPL 14 calls @0702 for the first guard before the WHILE. CHAIN starts at Player1 and
    includes that guard. Translating the call separately would give its orders to every 55."""
    return C.GAME == 'ds1' and (chunk, addr) == (14, 0x06d3)


def translate(ch, k, env, chunk, ctx):
    """The actions of the loop at ch.ins[k], or None; its variable gets the value the loop ends with."""
    from translate import actions as A
    at = (chunk, ch.ins[k].addr)
    if C.GAME == 'ds2' and at not in DS2_SITES:
        return alarm(ch, k, env, chunk, ctx)
    if C.GAME == 'ds1' and at in WHOLE:
        oid, new, most, addr = WHOLE[at]
        ins = ch.ins[ch.index(addr)]
        acts, why = A.map_action(gplir.Instr(ins.addr, ins.op, ins.name, [*ins.args[:2], ('name', oid)], ins.extra), env, chunk, ctx)
        if why:
            return None
        # no Python: the region's init runs it as well, while the party arrives (DSExpr._where)
        name, out = f'"DS{oid}"', []
        for n in range(1, most + 1):                # each gives the shared name up, so the next one answers to it
            out += [A._stamp(new, name), f'ActionOverride({name},Attack(Player1))', f'SetScriptName({name},"DS{oid}_P{n}")']
        out += [f'SetScriptName("DS{oid}_P{n}",{name})' for n in range(1, most + 1)]
        placed = ctx.times_placed(ctx.region, oid)
        if placed and '_owner' not in env and '_geom' not in env:
            # a dialog's own clones get no numbers: all are named DS<oid>, the newest answers first (GPL 11@0x012d, Chaero 41)
            # An order to DS<oid> would go to the placed ones too, so each is renamed before it gets its own
            out = [a for n in range(1, CLONES + 1) for a in (
                f'SetScriptName({name},"DS{oid}_P{n}")', A._stamp(new, f'"DS{oid}_P{n}"'), f'ActionOverride("DS{oid}_P{n}",Attack(Player1))')]
            out += [f'SetScriptName("DS{oid}_P{n}",{name})' for n in range(1, CLONES + 1)]
        elif placed:                                # instances.name_created_copies numbers the clones behind the placed ones
            out = [a for n in range(placed + 1, placed + CLONES + 1)
                   for a in (A._stamp(new, f'"DS{oid}_{n}"'), f'ActionOverride("DS{oid}_{n}",Attack(Player1))')]
        return out + [C.order_set(oid, 'HUNT')] + acts + _end(ch, k, env, chunk)
    sites = SITES if C.GAME == 'ds1' else DS2_SITES
    if at not in sites:
        return None
    old, new, reach, orders = sites[at]
    enc = R._Encoder(env, chunk, ctx)
    try:
        geo = enc.geometry()
        me = enc.spoke_at() if at in SPEAKER else enc.point('Player1' if at in CHAIN or at in DS2_SITES else 'Myself')
        near = {f'p{o}': enc.point(f'"DS{o}"') for o in (1358, 1359) if any(f'{{p{o}}}' in c for c, _a in orders)}
        placed = ctx.times_placed(ctx.region, old)
        if placed or not ctx.copies(old)[1]:
            names = [f'DS{old}' if n == 1 else f'DS{old}_{n}' for n in range(1, placed + 1)]
            copies = ','.join(f'o({enc.point(chr(34) + n + chr(34))},{n})' for n in names)
        else:                                       # made by scripts, all named DS<old>: DSExpr gives the names back
            copies, enc.post = enc.copies(old, 0, R.PEEL, True)[3:-1], []
    except R._No:
        return None
    if not copies:
        return None
    if len(orders) > 1 and '_P1)' in copies:
        return None                                 # the first call would give the names back
    out = []
    for i, (cond, acts) in enumerate(orders):
        cond = cond.format(me=me, geo=geo, **near)
        text = f'{"chain" if at in CHAIN else "each"}({cond},{reach},of({me}),of({copies}),{int(at not in WITH_IT)},{geo})'
        stamp = [A._stamp(new, '[@]')] if i == 0 and new is not None else []
        out += R._call(enc if i == 0 else [], '|'.join([text, *stamp, *acts]), ctx)
    return out + _end(ch, k, env, chunk)


# GPL 324: caller SET, WHILE, REQUEST, HUNT, old and new id.
SIGHT = (
    (0x127e, 0x12c8, 0x12f2, 0x12fc, 403, 563),
    (0x1290, 0x1307, 0x1331, 0x133b, 401, 564),
    (0x12a2, 0x1346, 0x1370, 0x137a, 556, 565),
    (0x12b4, 0x1385, 0x13af, 0x13b9, 521, 568),
)
SIGHT_CALLERS = {row[0]: row[-1] for row in SIGHT}


def alarm(ch, k, env, chunk, ctx):
    """The actions of a loop of ALARMS, or None."""
    at = (chunk, ch.ins[k].addr)
    if chunk == 324:
        for _, loop, _, _, old, new in SIGHT:
            if at[1] != loop:
                continue
            from translate import actions as A
            enc = R._Encoder(env, chunk, ctx)
            me = enc.point('Myself')
            # GPL 325/326 can make both shared and numbered 556s (see GPL 327 recall).
            placed, shared = (6, 5) if old == 556 else (ctx.times_placed(ctx.region, old), 1)
            copies = enc.copies(old, placed, shared, True)
            enc.post = []  # DSExpr restores the names after issuing the orders
            text = f'recruit({old},{new},10,of({me}),{copies},{enc.geometry()})'
            acts = [A._stamp(new, '[@]'), 'ChangeEnemyAlly([@],255)', 'ChangeSpecifics([@],7)', ATTACK]
            return R._call(enc, '|'.join([text, *acts]), ctx) + _end(ch, k, env, chunk)
    if at not in ALARMS:
        return None
    oids, reach, acts = ALARMS[at]
    enc, copies = R._Encoder(env, chunk, ctx), []
    try:
        geo, me = enc.geometry(), enc.point('Myself')
        for oid in oids:
            placed, made = ctx.times_placed(ctx.region, oid), ctx.is_made(oid)
            if placed or made:
                copies.append(enc.copies(oid, placed, SHARED if made else 1, True)[3:-1])
    except R._No:
        return None
    if not copies:
        return None
    enc.post = []                               # DSExpr gives the names back, behind the orders
    from translate import loops
    counter = C.var_key(('var', 'lnum', 0), chunk)
    loops._computed(env, [C.var_key(('var', 'lnum', 1), chunk), C.var_key(('var', 'lflag', 0), chunk), counter], C.STALE)
    env[counter] = oids[-1] + 1
    C.set_register(env, C.REG_OTHER, None)
    C.set_register(env, C.REG_OTHER1, None)
    return R._call(enc, '|'.join([f'alarm({reach},of({me}),of({",".join(copies)}),{geo})', *acts]), ctx)


# Castle 1D places four wyverns and GPL 17@0a70/0a81 can add two on the terrace.
# Their script names stay distinct even when lever 2268 converts every 260 to 160.
WYVERNS = ['DS260'] + [f'DS260_{n}' for n in range(2, 7)]


def spiders(ch, env, ctx):
    """GPL 203@01aa. Capture all five placements before any of them starts moving."""
    from actors import instance_name
    from translate import actions as A
    enc = R._Encoder(env, 203, ctx)
    copies = []
    for i in range(1, 6):
        name = instance_name(147, i)
        slot = enc.point(f'"{name}"')
        copies.append(f'o({slot},{name})')
    queen = enc.point('"DS40"')
    # This encounter stays in 1E. Include the diamond's horizontal offset for the iso trial.
    p = areaproj.of(ctx.areas[ctx.region], ctx.scale)
    x0, y0, _, y1 = p.crop
    geometry = f'{x0},{y0},{p.scale},{y1 - y0}' if p.iso else enc.geometry()
    walk = f'do(spiders(35,of({queen}),of({",".join(copies)}),{geometry}))'
    C.set_register(env, C.REG_OTHER, '"DS147"', 147)
    triggers = []
    for addr in (0x01d5, 0x01dc):
        acts, why = A.map_action(ch.ins[ch.index(addr)], env, 203, ctx)
        assert not why, why
        triggers.extend(acts)
    C.set_register(env, C.REG_OTHER, None)
    near = ['ChangeEnemyAlly([@],29)', *A.flee_actions('[@]')]
    far = ['ActionOverride([@],DestroySelf())']
    orders = R._call(enc, '|'.join([walk, '#1', *near, '#2', *far, '#3', C.order_set(147, 'FLEE'), *triggers]), ctx)
    # Every pick gets the id. Keep this in BAF for instance expansion and objid.write's spell scan.
    return orders + [A._stamp(53, '"DS147"')]


def wyvern_alarm(ctx):
    """GPL 17@0246. Count living converts and send them the 03fb orders.
    The ordinary branch still handles the original 160 and the shared globals."""
    copies = ','.join(f'o(0,{name})' for name in WYVERNS)
    return R._call([], f'called(160,of({copies}))|ChangeEnemyAlly([@],255)|ForceAIScript("DSCOMBAT",[@],7)|{ATTACK}', ctx)


def orders(ins, chunk, ctx):
    """The actions of a statement of BEHIND or LATER, or None for any other."""
    at = (chunk, ins.addr)
    if C.GAME == 'ds2' and chunk == 324:
        for _, _, request, hunt, _, new in SIGHT:
            if ins.addr in (request, hunt):
                return [] if ins.addr == request else [C.order_set(new, 'HUNT')]
    if C.GAME == 'ds2' and at == (21, 0x08b1) and ins.name == 'TELEPORT':
        # GPL 5 stamps the sender and listeners but leaves their script names intact.
        # As in alarm(), peel the shared names until DSExpr has issued all orders.
        pre, names = [], []
        for oid in DRAXANS:
            name = f'DS{oid}'
            if ctx.is_made(oid):
                for k in range(1, SHARED + 1):
                    names.append(f'{name}_P{k}')
                    pre.append(f'SetScriptName("{name}","{names[-1]}")')
            else:
                names.append(name)
            names.extend(f'{name}_{k}' for k in range(2, ctx.times_placed(ctx.region, oid) + 1))
        copies = ','.join(f'o(0,{n})' for n in names)
        return R._call(pre, f'called(188,of({copies}))|ActionOverride([@],DestroySelf())', ctx)
    if C.GAME != 'ds1' or at in BEHIND:
        return list(BEHIND[at]) if C.GAME == 'ds1' else None
    if at not in LATER:
        return None
    old, new, acts = LATER[at]
    names = [f'DS{old}' if n == 1 else f'DS{old}_{n}' for n in range(1, ctx.times_placed(ctx.region, old) + 1)]
    if not names:
        return None
    text = f'called({new},of({",".join(f"o(0,{n})" for n in names)}))'
    return R._call([], '|'.join([text, *acts]), ctx) + [C.order_set(new, 'HUNT')]


def _end(ch, k, env, chunk):
    """What the loop leaves in its variable: the SET of its ELSE."""
    end = gplir.addr_of(ch.ins[k].args[0])
    i = next(j for j in ch.ins[k:] if j.name == 'ELSE' or j.addr >= end)
    if i.addr >= end:
        return []
    s = ch.ins[ch.index(i.addr + i.size)]
    v = s.args[1][1]
    env[C.var_key(s.args[0], chunk)] = v
    return [f'SetGlobal("{C.var_name(s.args[0][1], s.args[0][2], chunk)}","GLOBAL",{v})']
