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
            if i.name in JUMPS:
                self.join(gplir.addr_of(i.args[JUMPS[i.name]]), new)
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
            elif c is not ins and n not in C.REG_KEEPING_CALLS and not C._condition_request(c):
                r8 = frozenset([ANY])
        return r8, r12


_FLOWS = {}


def held(chunk, addr, reg, ctx):
    """The ids gname[reg] can hold at (chunk, addr), ANY among them for an object the chunk does not name."""
    key = (C.GAME, chunk)
    if key not in _FLOWS:
        _FLOWS[key] = Flow(ctx.chunk(chunk))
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
    area = (getattr(ctx, 'areas', None) or {}).get(getattr(ctx, 'region', None))
    if area is None:
        return None
    return {abs(a['oid']) for a in area.actors if a.get('oid')} & set(C.MINDS)


def _with(ins, k, oid):
    return gplir.Instr(ins.addr, ins.op, ins.name, [*ins.args[:k], ('name', oid), *ins.args[k + 1:]], ins.extra)


def actions(ins, env, chunk, ctx, plain):
    """The actions of `ins`, whose object the translator does not know, or None. plain: actions._map_action."""
    k = OBJECT.get(ins.name)
    if ins.name == 'REQUEST' and C.static(ins.args[0], env, chunk) in REQUESTS:
        k = 1
    if k is None or len(ins.args) <= k:
        return None
    if C.obj_ref(C.unwrap(ins.args[k]), env, chunk) == 'Myself' and 1 < len(C.DIALOG_SPEAKERS) <= MOST:
        # a talk of several creatures (GPL 14@0x0004 `CLEAR_LOS(gname[6])`: 190 and 191): whoever speaks
        return _cases(ins, k, C.DIALOG_SPEAKERS, 'Myself', env, chunk, ctx, plain)
    u = C.unwrap(ins.args[k])
    if u[0] == 'call' and u[1].name == 'NUMTONAME' and ins.name not in HANDLERS:
        v = _named(u)
        return _cases(ins, k, creatures(ctx), v, env, chunk, ctx, plain) if isinstance(v, tuple) else None
    reg = register(ins.args[k])
    if reg is None or env.get(f'_reg{reg}') or env.get(f'_reg{reg}_party'):
        return None
    ids = held(chunk, ins.addr, reg, ctx)
    if len(ids) == 1 and isinstance(next(iter(ids)), tuple):
        return None if ins.name in HANDLERS else _cases(ins, k, creatures(ctx), next(iter(ids)), env, chunk, ctx, plain)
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


def _cases(ins, k, known, who, env, chunk, ctx, plain):
    """... for each of the objects `known`; who: 'Myself', the variable that holds the id, or None for
    gname[12]. An object that is none of them is not in the region: the statement finds nobody."""
    if not known or len(known) > (MOST_HANDLERS if ins.name in HANDLERS else MOST):
        return None
    cases, after = [], []
    for oid in sorted(known):
        env2 = dict(env)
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
