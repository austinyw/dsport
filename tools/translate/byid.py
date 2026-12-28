"""Statements on an object that only the game knows (task gpl-sites-r3-objects).

gname[12], the object of the last SET_OTHER, outlives its handler (DSUN.EXE clears only 0x363-0x367 when one starts), so a
talk or a sight handler orders the object an earlier script chose: GPL 172@0x0442 `FLEE(gname[12])` is whoever the
party met. The port keeps its id in the global DS_OTHER1 (core.OTHER1_GLOBAL). Such a statement becomes one Python
call with the actions for each object it can be:

    g(DS_OTHER1)|#401|ActionOverride("DS401",Attack(Player1))|#418|...      (DSExpr._case)

Which objects it can be is read from the code (`Flow`): what each SET_OTHER on a way to the statement leaves, and, where
a way comes in from outside the chunk or from a handler's own object, every creature of the region. gname[8] has no
global; where every way to a statement leaves the same object in it, it is that object, or the one whose id is in a
variable that has not changed since (`RANGE(gname[5], NUMTONAME(gnum[34]))`, GPL 27@0x000c).
"""
import gplir
from translate import core as C

R8, R12 = C.REG_OTHER, C.REG_OTHER1
ANY = '?'                       # an object the chunk's code does not name
MOST = 48                       # objects one statement is written for
MOST_HANDLERS = 12              # ... when each gets a handler of its own in its script
HANDLERS = {'CREATE_NOORDERS_TRIGGER', 'CREATE_INLOS_TRIGGER', 'CREATE_NOTINLOS_TRIGGER', 'CREATE_ATTACK_TRIGGER'}
# command -> its object argument; REQUEST codes: SET_ALLEGIANCE, TRANSFORM, TOGGLE_STATE
OBJECT = {'HUNT': 0, 'FLEE': 0, 'CLEAR_LOS': 0, 'CREATE_TALKTO_TRIGGER': 2, 'TELEPORT': 0, **{n: 2 for n in HANDLERS}}
REQUESTS = {5, 9, 18}
JUMPS = {'IF': 0, 'WHILE': 0, 'ELSE': 0, 'WEND': 0, 'JUMP': 0, 'ORELSE': 0, 'IFCOMPARE': 1}
ENDS = {'ELSE', 'WEND', 'JUMP', 'EXIT_GPL', 'END_FUNCTION', 'LOCAL_RET'}


def _calls(x):
    """The calls inside instruction or expression `x`, inner ones first."""
    if hasattr(x, 'args'):
        for a in x.args:
            yield from _calls(a)
        yield x
    elif isinstance(x, (list, tuple)):
        for y in x:
            yield from _calls(y)


def _named(e):
    """The id in name(-n), NAMETONUM(name(-n)) or a number; the variable that holds it; else ANY."""
    e = C.unwrap(e)
    if e[0] == 'call' and e[1].name in ('NAMETONUM', 'NUMTONAME'):
        return _named(e[1].args[0])
    if e[0] == 'var' and e[1] in ('gnum', 'lnum', 'gbignum', 'lbignum'):
        return tuple(e[:3])
    if e[0] in ('name', 'num') and isinstance(e[1], int) and e[1] > 0:
        return e[1]
    return ANY


def _field_read(c):
    """DS2 REQUEST 48 (GET_FIELD) only reads its object: "other" stays (GPL 244@0x07ea, between a RANGE and the TRANSFORM of
    what it found). gplir makes most of them fields; hit points (field 13) stay a call."""
    return C.GAME == 'ds2' and c.name == 'REQUEST' and bool(c.args) and C.unwrap(c.args[0]) == ('num', 48)


class Flow:
    """What gname[8] and gname[12] can hold at each address of a chunk: {address: (ids, ids)}. A RANGE without a match
    leaves gname[8] alone; scripts test for that before they use it (as core.clobber_registers takes it)."""

    def __init__(self, ch):
        self.ch, self.at = ch, {}
        rets, targets = {}, set()
        for i in ch.ins:
            if i.name == 'CALL_LOCAL':
                rets.setdefault(gplir.addr_of(i.args[0]), []).append(i.addr + i.size)
                targets.add(gplir.addr_of(i.args[0]))
        after = {j.addr for i, j in zip(ch.ins, ch.ins[1:]) if i.name in ('END_FUNCTION', 'EXIT_GPL', 'LOCAL_RET')}
        # every address behind an end can be a handler's: a trigger or a CALL_GLOBAL may start there
        self.todo = []
        unknown = (frozenset([ANY]), frozenset([ANY]))
        for a in {ch.ins[0].addr, *after} if ch.ins else ():
            self.join(a, unknown)
        back = [r for rs in rets.values() for r in rs]
        while self.todo:
            a = self.todo.pop()
            k = ch.index(a)
            if k is None:
                continue
            i, state = ch.ins[k], self.at[a]
            new = self.step(i, state)
            if i.name in JUMPS:                          # a false IF enters its ELSE's body (GPL 47@0x0321)
                self.join(ch.false_target(i) if i.name == 'IF' else gplir.addr_of(i.args[JUMPS[i.name]]), new)
            if i.name == 'CALL_LOCAL':
                self.join(gplir.addr_of(i.args[0]), new)
                continue                                 # goes on where the routine returns
            if i.name == 'LOCAL_RET':
                for r in back:
                    self.join(r, new)
            if i.name not in ENDS:
                self.join(a + i.size, new)

    def join(self, a, state):
        old = self.at.get(a)
        new = state if old is None else tuple(x | y for x, y in zip(old, state))
        if new != old:
            self.at[a] = new
            self.todo.append(a)

    def step(self, ins, state):
        r8, r12 = state
        if ins.args and isinstance(ins.args[0], tuple) and ins.args[0][:1] == ('var',):      # written: no longer the id
            v = tuple(ins.args[0][:3])
            r8, r12 = (frozenset(ANY if x == v else x for x in r) for r in (r8, r12))
        for c in _calls(ins):
            n = c.name
            if n in C.REG_SETTING_CALLS and len(c.args) > C.REG_SETTING_CALLS[n]:
                b = C.unwrap(c.args[C.REG_SETTING_CALLS[n]])
                reg = b[2] if b[:2] == ('var', 'gname') else None
                r8 = r8 if reg == R8 else r12 if reg == R12 else frozenset([_named(b)])
            elif n == 'CLONE':
                r8 = frozenset([_named(c.args[0])])
            elif n == 'REQUEST' and C.unwrap(c.args[0]) == ('num', 9):
                r8 = frozenset([_named(c.args[2])])
            elif n == 'SET_OTHER':
                a = C.unwrap(c.args[0])
                reg = a[2] if a[:2] == ('var', 'gname') else None
                r12 = r12 if reg == R12 else r8 if reg == R8 else frozenset([_named(a)])
            elif n in ('GETPARTY', 'SEARCH', 'CALL_GLOBAL', 'FIGHT'):
                r8 = frozenset([ANY])
                if n == 'CALL_GLOBAL':
                    r12 = r12 | {ANY}
            elif c is not ins and n not in C.REG_KEEPING_CALLS and not C._condition_request(c) and not _field_read(c):
                r8 = frozenset([ANY])
        return r8, r12


_FLOWS = {}

# What gname[12] can be in a routine that other chunks call or register: {(chunk, first, last address): ids}. GPL
# 137@0x0fa5, the arena guards' alarm: its callers are the sight handlers of 90, 293 and 317 (137@0x0f1e), the attack
# handlers of 29, 90, 293, 317 and 326, and the talks of 29 (GPL 141) and 37 (GPL 145); each does SET_OTHER of its own
# creature or of 29, 37 or 88 first.
FROM_CALLERS = {('ds1', 137, 0x0fa5, 0x115b): frozenset({29, 37, 88, 90, 293, 317, 326}),
                # Ptar's talk: 47@0x022f has just found his captive 445, and 47@0x02fb makes her "other"
                # 145@0x0001 made the speaker, 326, "other" before it called 0x00b8
                ('ds2', 145, 0x00b8, 0x0299): frozenset({326}),
                ('ds2', 47, 0x0242, 0x0242): frozenset({445}),
                # only GPL 321@0x017d and MAS 52@0x01e6 register the sight handler, both on 5860
                ('ds2', 311, 0x0032, 0x006d): frozenset({5860}),
                # the throne room's two door guards: 59@0x0151 and 0x015d (talk) make themselves "other", the sight
                # handler 59@0x0260 (MAS 59@0x011f) and the end of the talk (0x0328) send that one back to his place
                ('ds2', 59, 0x0260, 0x030d): frozenset({476, 477}), ('ds2', 59, 0x05e0, 0x0665): frozenset({476, 477})}
# ... and gname[8]: the walker GPL 197@0x04ec-0x0530 has made just before its only CALL_LOCAL(0x0548) is NUMTONAME(lnum[2])
OTHER_FROM_CALLERS = {('ds2', 197, 0x0548, 0x06bb): frozenset({('var', 'lnum', 2)})}
# Who can be the attacker (gname[6]) that a handler gives triggers to, when no party member is: {(chunk, first, last
# address): ids}. The party's attacks take another branch or do nothing here (actions._party_register), so it is a
# creature a spell turned on its own side: the arena's guards (137), the temple's 9 hit by its two companions (114)
ATTACKERS = {('ds1', 137, 0x0fa5, 0x11bb): FROM_CALLERS['ds1', 137, 0x0fa5, 0x115b],
             ('ds1', 114, 0x0b94, 0x0c4d): frozenset({64, 142}), ('ds1', 18, 0x0293, 0x02ca): frozenset({58})}
# The levers and doors whose USE starts a talk that orders gname[6], the party member who clicked: he has no sight
# trigger for CLEAR_LOS to remove (GPL 137@0x11b2, from GPL 138@0x0300, 0x0331 and 0x0393)
USED = {2141, 2142, 2143, 2144, 2155, 2156}

def held(chunk, addr, reg, ctx):
    """The ids gname[reg] can hold at (chunk, addr), ANY among them for an object the chunk does not name."""
    key = (C.GAME, chunk)
    if key not in _FLOWS:
        _FLOWS[key] = Flow(ctx.chunk(chunk))
    for (game, ch, first, last), ids in (FROM_CALLERS if reg == R12 else OTHER_FROM_CALLERS).items():
        if (game, ch) == key and first <= addr <= last:
            return ids
    state = _FLOWS[key].at.get(addr)
    return frozenset([ANY]) if state is None else state[reg == R12]


def register(e):
    """8 or 12 for gname[8|12], or obj_special(0x20 + it).0 / .72, the same object; else None."""
    e = C.unwrap(e)
    if e[:2] == ('var', 'gname') and e[2] in (R8, R12):
        return e[2]
    if e[0] == 'field' and e[1][0] == 'special' and C.fpath(e) == C.F_ID and e[1][1] - 0x20 in (R8, R12):
        return e[1][1] - 0x20
    return None


def creatures(ctx):
    """The creatures region ctx.region places, or None when it isn't known."""
    got = ctx.placed_creatures(ctx.region) if getattr(ctx, 'areas', None) and hasattr(ctx, 'region') else None
    return None if got is None else set(got)


def in_variable(var, chunk, ctx, addr):
    """The objects whose id the variable can hold: the ids the scripts put into it (idvars.scan), else, as when a loop
    counts it, any creature of the region (None: not known). (_cases drops a statement that has too many.)"""
    from translate import idvars
    here = idvars.at(var, chunk, addr)
    if here:
        return here
    known = idvars.VALUES.get(C.var_key(var, chunk))
    return creatures(ctx) if known is None or C.var_key(var, chunk) in idvars.LOOSE else {o for o in known if o > 0}


def on_actor(ins):
    """Is `ins` an order, a trigger or a mind for gname[6]?"""
    k = 0 if ins.name in ('SET', 'SETRECORD') else OBJECT.get(ins.name)
    if k is None or len(ins.args) <= k:
        return False
    a = C.unwrap(ins.args[k])
    return a[:3] == ('var', 'gname', 6) if ins.name not in ('SET', 'SETRECORD') else \
        a[0] == 'field' and a[1] == ('special', 0x26) and C.fpath(a) in C.F_MIND


def _is_actor(e):
    """gname[6], or obj_special(0x26).0, the same object?"""
    e = C.unwrap(e)
    return e[:3] == ('var', 'gname', 6) or e[0] == 'field' and e[1] == ('special', 0x26) and C.fpath(e) == C.F_ID


def _attackers(ins, chunk):
    """The creatures ATTACKERS names for the attacker at `ins`, or None."""
    for (game, ch, first, last), ids in ATTACKERS.items():
        if (game, ch) == (C.GAME, chunk) and first <= ins.addr <= last:
            return ids
    return None


def _with(ins, k, oid):
    return gplir.Instr(ins.addr, ins.op, ins.name, [*ins.args[:k], ('name', oid), *ins.args[k + 1:]], ins.extra)


def actions(ins, env, chunk, ctx, plain):
    """The actions of `ins`, whose object the translator does not know, or None. plain: actions._map_action."""
    if env.get('_idle_host') is not None and on_actor(ins):
        # a dialog that an idle or sight handler of scenery starts (GPL 137@0x1065, from 2264's 1@136): a thing has no
        # orders and no mind, but its triggers are replaced
        if ins.name not in HANDLERS:
            return []
        acts, why = plain(_with(ins, OBJECT[ins.name], env['_idle_host']), env, chunk, ctx)
        return None if why else acts
    if ins.name == 'CLEAR_LOS' and _is_actor(ins.args[0]) and not env.get('_regid6') and (
            env.get('_regid6') == 0 or env.get('_reg6') == C.ATTACKER or C.actor_unknown(env)) and not _attackers(ins, chunk):
        # an attack handler's attacker (GPL 23@0x0028, 87@0x0f38, 89@0x18e3, 123@0x0020): a party member, who has no sight
        # trigger to clear (actions._party_register), or a creature that already fights
        return []
    if ins.name == 'CLEAR_LOS' and on_actor(ins) and C.GAME == 'ds1' and C.DIALOG_SPEAKERS and set(C.DIALOG_SPEAKERS) <= USED:
        return []
    if ins.name in ('SET', 'SETRECORD'):
        return _mind(ins, env, chunk, ctx, plain)
    k = OBJECT.get(ins.name)
    if ins.name == 'REQUEST' and C.static(ins.args[0], env, chunk) in REQUESTS:
        k = 1
    if k is None or len(ins.args) <= k:
        return None
    if C.obj_ref(C.unwrap(ins.args[k]), env, chunk) == 'Myself' and 1 < len(C.DIALOG_SPEAKERS) <= MOST:
        # a talk of several creatures (GPL 14@0x0004 `CLEAR_LOS(gname[6])`: 190 and 191): whoever speaks
        return _cases(ins, k, C.DIALOG_SPEAKERS, 'Myself', env, chunk, ctx, plain)
    if env.get('_reg6') == C.ATTACKER and on_actor(ins):
        ids = _attackers(ins, chunk)
        if ids:
            return _cases(ins, k, ids, C.ATTACKER, env, chunk, ctx, plain)
    u = C.unwrap(ins.args[k])
    if u[0] == 'call' and u[1].name == 'NUMTONAME':
        v = _named(u)
        return _cases(ins, k, in_variable(v, chunk, ctx, ins.addr), v, env, chunk, ctx, plain) if isinstance(v, tuple) else None
    reg = register(ins.args[k])
    if reg is None or env.get(f'_reg{reg}') or env.get(f'_reg{reg}_party'):
        return None
    made = env.get(f'_reg{reg}_var')                  # the creature this path has just made
    ids = frozenset([made]) if made else held(chunk, ins.addr, reg, ctx)
    if len(ids) == 1 and isinstance(var := next(iter(ids)), tuple):
        now = C.static(var, env, chunk)
        now = C.name_value(now) or now
        if isinstance(now, int) and not isinstance(now, bool) and now > 0:       # the path knows the variable's value
            acts, why = plain(_with(ins, k, now), env, chunk, ctx)
            return None if why else acts
        return _cases(ins, k, in_variable(var, chunk, ctx, ins.addr), var, env, chunk, ctx, plain)
    if len(ids) == 1 and ANY not in ids:
        acts, why = plain(_with(ins, k, *ids), env, chunk, ctx)
        return None if why else acts
    if reg != R12:
        return None
    known = {i for i in ids if isinstance(i, int)}
    if known != ids:
        here = creatures(ctx)
        if here is None:
            return None
        known |= here
    return _cases(ins, k, known, None, env, chunk, ctx, plain)


def _mind(ins, env, chunk, ctx, plain):
    """`gname[12].75 = v`, the mind of an object only the game knows -> actions, or None."""
    ref = C.unwrap(ins.args[0])
    if ref[0] != 'field' or C.fpath(ref) not in C.F_MIND or ref[1] != ('special', 0x20 + R12) or env.get(f'_reg{R12}'):
        return None
    ids = held(chunk, ins.addr, R12, ctx)
    if ANY in ids or not all(isinstance(i, int) for i in ids):
        return None
    cases = []
    for oid in sorted(ids):
        one = gplir.Instr(ins.addr, ins.op, ins.name, [('field', ('obj', oid), (75,)), *ins.args[1:]], ins.extra)
        acts, why = plain(one, dict(env), chunk, ctx)
        if why:
            return None
        cases += [f'#{oid}', *acts]
    from translate import runtime
    return runtime.by_case(f'g({C.OTHER1_GLOBAL})', cases, env, chunk, ctx)


def transforms_by_id(ctx, chunk, addr):
    """Does the USE/LOOK handler at (chunk, addr) TRANSFORM the clicked object into one counted from its own id
    (`REQUEST(9, gname[7], lnum[0] + 3)`, lnum[0] = the id used: the berry bushes 3535-3540 of GPL 38@0x013a)?"""
    def hit(i):
        if i.name != 'REQUEST' or len(i.args) < 3 or i.args[0] != ('num', 9) or C.unwrap(i.args[1]) != ('var', 'gname', 7):
            return False
        e = C.unwrap(i.args[2])
        v = C.unwrap(e[1][0]) if e[0] == 'bin' else e
        return v[0] == 'var' and (chunk, C.var_key(v, chunk)) in C.USED_LOCALS
    return any(hit(i) for i in ctx.chunk(chunk).ins) and C.reads_reg_from(ctx, chunk, addr, 'transforms_by_id', hit=hit)


def _used_local(ins, chunk, ctx):
    """The variable set to the id of the object used right before `ins`, or None: `lnum[0] = NAMETONUM(gname[7])`,
    `TRANSFORM(gname[7], lnum[0] + 3)` (the picked berry bushes 3538-3540, GPL 38@0x01bf)."""
    ch = ctx.chunk(chunk)
    at = ch.index(ins.addr)
    last = ch.ins[at - 1] if at else None
    if last is None or last.name != 'SET' or C.unwrap(last.args[0])[0] != 'var' or not C.is_used_id(C.unwrap(last.args[1])):
        return None
    return C.var_key(C.unwrap(last.args[0]), chunk)


def _cases(ins, k, known, who, env, chunk, ctx, plain):
    """... for each of the objects `known`; who: 'Myself', the variable that holds the id, or None for
    gname[12]. An object that is none of them is not in the region: the statement finds nobody."""
    if not known or len(known) > (MOST_HANDLERS if ins.name in HANDLERS else MOST):
        return None
    cases, after = [], []
    used = _used_local(ins, chunk, ctx) if who == 'Myself' else None
    for oid in sorted(known):
        env2 = dict(env)
        if used:
            env2[used] = oid
        if isinstance(who, tuple):
            env2[C.var_key(who, chunk)] = ('name', oid)     # `TRANSFORM(gname[8], lnum[4] - 6000)` (GPL 244@0x0892)
        acts, why = plain(_with(ins, k, oid), env2, chunk, ctx)
        if why or any('Myself' in a and not a.startswith('ActionOverride(') or '|' in a or 'LastTalkedToBy' in a for a in acts):
            return None
        after.append({x: env2.get(x) for x in (f'_reg{R8}', f'_regid{R8}')})
        if acts:
            cases += [f'#{oid}', *acts]
    if after[0] != {x: env.get(x) for x in after[0]} or any(a != after[0] for a in after):
        same = all(a == after[0] for a in after)                     # TRANSFORM: the new object is "other"
        C.set_register(env, R8, after[0][f'_reg{R8}'] if same else None, after[0][f'_regid{R8}'] if same else None)
    if not cases:
        return []
    from translate import runtime
    return runtime.by_case(who or f'g({C.OTHER1_GLOBAL})', cases, env, chunk, ctx)
