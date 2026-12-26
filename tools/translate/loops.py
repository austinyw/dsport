"""Loops over the party that only find something out, computed in one go by the game (task gpl-sites-r3-values).

    it = 9999; done = 0
    WHILE done == 0:  it = GETPARTY(it);  IF it != 9999: <body>;  ELSE done = 1

DSUN.EXE walks its members at once. The port walks them slot by slot where it still knows `it` (bafbuild.party_step),
and one with cell tests as one rectangle test (party_scan). Where the counters are no longer known, or a dialog would
need a page per member, the loop becomes one value per variable its body writes (DS1 GPL 14@0x054c, 174@0x0d13, 2@0x036f,
47@0x097f):

    count   `v++` under a test                    party(<test>)                how many members pass it
    flag    `v = k` under a test                  if(party(<test>),k,<what v held>)
    name    `lstr = member's name`, then the end  the token of lstr gets the name of the first who passes it

<test> is asked for each member (DSExpr._party): mx(..), my(..) are the member's cell, mst(<stat>) a stat, and `me` the
member where an object is expected. A body that does anything else is left alone.

`n = 9999; WHILE SETTHING(who, n): <body>; n--` walks the things someone carries (gname[11], `obj_special(0x2b)`). Three of
these loops are known (`pack_step`):

    GPL 153@0x087e  is the 30120 that TAKE has just handed over spent (field 86 = 0)? Its counter tells.
    GPL 66@0x0f6d   a second one of what is held in a hand (field 85): dup(<who>,<slot>)
    GPL 137@0x0a65  the weapon in the hand (gpl._GRATE): hold(<who>,<slot>), its id into the counter

`cell_loop` is another kind, for both builders: a loop over doors and cells whose counters are known. It lives here and
not in bafbuild, since dlgbuild must not import that (dialog-cache-dlgbuild-imports-bafbuild).
"""
import gplir
from translate import core as C

ME = 'Member'                   # the IE text that stands for GETPARTY's member while a test is encoded; never emitted
SKIP = {'SOURCE_TRACE', 'NOP'}
MEMBER = ('var', 'gname', C.REG_OTHER)
INCDEC = {'BYTE_INC', 'WORD_INC', 'LONG_INC', 'BYTE_DEC', 'WORD_DEC', 'LONG_DEC',
          'BYTE+=', 'WORD+=', 'LONG+=', 'BYTE-=', 'WORD-=', 'LONG-='}
# cell_loop: the REQUESTs (doors, toggles, cells, allegiance) and the other instructions of a loop that
# runs whole in one response
LOOP_REQUESTS = {2, 5, 10, 11, 12, 13, 18}
LOOP_FLOW = {'WHILE', 'WEND', 'IF', 'ELSE', 'ENDIF', 'IFCOMPARE', 'CMPEND', 'HUNT'}


class _Not(Exception):
    """Not such a loop."""


def _start(ch, k):
    """The constants that the SETs right in front of the loop's ACCUM (ch.ins[k]) leave: {variable: value}."""
    out, k = {}, k - 1
    while k >= 0 and ch.ins[k].name == 'SET' and ch.ins[k].args[0][0] == 'var' and ch.ins[k].args[1][0] == 'num':
        out.setdefault(ch.ins[k].args[0], ch.ins[k].args[1][1])
        k -= 1
    return out


def _true(e, values):
    """Is the test `e` of one variable true with the constants `values`?"""
    e = C.unwrap(e)
    if e[0] == 'var':
        return bool(values.get(e))
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in C._CMP and e[1][2][0] == 'num' and e[1][0] in values:
        return C._CMP[e[1][1]](values[e[1][0]], e[1][2][1])
    raise _Not


def _tests_vars(e, names):
    if isinstance(e, gplir.Instr):
        return _tests_vars(e.args, names) or _tests_vars(e.extra, names)
    if isinstance(e, dict):
        return any(_tests_vars(x, names) for x in e.values())
    return any(e == n for n in names) or isinstance(e, (list, tuple)) and any(_tests_vars(x, names) for x in e)


def party(ch, k):
    """The WHILE at ch.ins[k] is such a loop -> ([(variable, kind, value or None, test, what it held or None)], `it`,
    (done variable, its last value), the address behind it), else None."""
    try:
        return _party(ch, k)
    except (_Not, IndexError, KeyError, TypeError):
        return None


def _party(ch, k):
    ins = ch.ins
    loop, end = ins[k], gplir.addr_of(ins[k].args[0])
    body = [i for i in ins[k + 1:] if i.addr < end and i.name not in SKIP]
    if loop.name != 'WHILE' or ins[k - 1].name != 'ACCUM' or len(body) < 6 or body[-1].name != 'WEND':
        return None
    step, acc, iff = body[:3]
    if step.name != 'SET' or acc.name != 'ACCUM' or iff.name != 'IF':
        return None
    it, val = step.args[0], C.unwrap(step.args[1])
    if val[0] != 'call' or val[1].name != 'GETPARTY' or list(val[1].args) != [it] \
            or C.unwrap(acc.args[0]) != ('bin', (it, '!=', ('num', 9999))):
        return None
    held = _start(ch, k - 1)
    if held.get(it) != 9999 or not _true(ins[k - 1].args[0], held):
        return None
    els_at = gplir.addr_of(iff.args[0])
    j = next((n for n, i in enumerate(body) if i.name == 'ELSE' and i.addr <= els_at <= i.addr + i.size), None)
    if j is None or [i.name for i in body[j + 1:]] != ['SET', 'ENDIF', 'WEND']:
        return None
    done, last = body[j + 1].args
    if last[0] != 'num' or done not in held or _true(ins[k - 1].args[0], {**held, done: last[1]}):
        return None
    found, stops, stack, acc, cell = [], [], [], None, False
    for i in body[3:j]:
        if i.name == 'GETXY' and i.args[0] == MEMBER:
            cell = True
        elif i.name == 'ACCUM':
            acc = i.args[0]
        elif i.name == 'IF':
            if acc is None:
                raise _Not
            stack.append((gplir.addr_of(i.args[0]), acc)); acc = None
        elif i.name == 'ENDIF':
            if not stack:
                raise _Not
            stack.pop()
        elif i.name == 'WORD_INC':
            found.append((i.args[0], 'count', None, tuple(t for _, t in stack)))
        elif i.name == 'SET' and i.args[1][0] == 'num' and i.args[0] == done:
            if i.args[1] != last:
                raise _Not
            stops.append(tuple(t for _, t in stack))
        elif i.name == 'SET' and i.args[1][0] == 'num' and i.args[0][0] == 'var':
            found.append((i.args[0], 'flag', i.args[1][1], tuple(t for _, t in stack)))
        elif i.name == 'STRING_COPY' and i.args[0][0] == 'var' and i.args[1][0] == 'field' \
                and i.args[1][1] == ('special', 0x20 + C.REG_OTHER) and C.fpath(i.args[1]) == (C.PLAYER_NAME_FIELD,):
            found.append((i.args[0], 'name', None, tuple(t for _, t in stack)))
        else:
            raise _Not
    names = [f[0] for f in found]
    tests = [t for f in found for t in f[3]]
    if stack or not found or len(set(names)) != len(names) or it in names or done in names \
            or _tests_vars(tests, {it, done, *names}) \
            or not cell and _tests_vars(tests, {('var', 'gname', 1), ('var', 'gname', 2)}):
        return None
    if stops:                                 # it ends at the first member who passes: only what that one sets
        if any(s != stops[0] for s in stops) or any(f[1] == 'count' or f[3] != stops[0] for f in found):
            return None
    elif any(f[1] == 'name' for f in found):
        return None
    return [(v, kind, x, t, held.get(v)) for v, kind, x, t in found], it, (done, last[1]), ch.false_target(loop)


THING = ('special', 0x20 + C.REG_THING)
F_WORN = (85,)                  # the slot an item is worn in (core.DS1_WORN_SLOTS)
HANDS = {2, 3, 10}              # missile weapon, right hand, left hand (GPL 66@0x0f3d)


def _pack(ch, k):
    """The WHILE at ch.ins[k] walks someone's things -> (who, the counter, the body without its end), else None."""
    ins, end = ch.ins, gplir.addr_of(ch.ins[k].args[0])
    acc = C.unwrap(ins[k - 1].args[0]) if ins[k - 1].name == 'ACCUM' else ('num', 0)
    if acc[0] != 'call' or acc[1].name != 'SETTHING' or _start(ch, k - 1).get(acc[1].args[1]) != 9999:
        return None
    who, n = acc[1].args
    body = [i for i in ins[k + 1:] if i.addr < end and i.name not in SKIP]
    if [i.name for i in body[-2:]] != ['WORD_DEC', 'WEND'] or body[-2].args[0] != n:
        return None
    return who, n, body[:-2]


def _handed(ch, k, oid, who):
    """Runs the loop at ch.ins[k] only when `TAKE(1, name(-oid), party, <who>) > 0`, right in front of it, moved one?
    `who` is gname[12], set in between to the one who got it."""
    ins = ch.ins[max(0, k - 6):k]
    for i, j, s in zip(ins, ins[1:], ins[2:]):
        if [i.name, j.name, s.name] != ['ACCUM', 'IF', 'SET_OTHER'] or who != ('var', 'gname', C.REG_OTHER1):
            continue
        t = C.unwrap(i.args[0])
        take = C.unwrap(t[1][0]) if t[0] == 'bin' and len(t[1]) == 3 and t[1][1:] == ('>', ('num', 0)) else None
        if take and take[0] == 'call' and take[1].name == 'TAKE' and take[1].args[1] == ('name', oid) \
                and take[1].args[3] == s.args[0]:
            return True
    return False


def pack_step(ch, k, env, chunk, ctx, stale):
    """... for the two loops over someone's things."""
    from translate import fields
    from translate import runtime as R
    try:
        got = _pack(ch, k)
    except (IndexError, TypeError):
        return None
    if got is None:
        return None
    who, n, body = got
    names = [i.name for i in body]
    test = C.unwrap(body[0].args[0]) if names[:2] == ['ACCUM', 'IF'] else None
    if test is None or test[0] != 'bin' or len(names) < 3 or names[2] != 'SET' or body[2].args[1][0] != 'num':
        return None
    flag, value = body[2].args[0], body[2].args[1][1]
    enc = R._Encoder(env, chunk, ctx)
    try:
        if names == ['ACCUM', 'IF', 'SET', 'ENDIF']:
            terms = [C.unwrap(t) for t in test[1][::2]]
            which = [t for t in terms if t[0] == 'bin' and t[1][:2] == (('field', THING, C.F_ID), '==')]
            rest = [t for t in terms if t not in which]
            if len(which) != 1 or len(rest) != 1 or test[1][1] != '&&' or which[0][1][2][0] != 'name' \
                    or not _handed(ch, k, which[0][1][2][1], who):
                return None
            enc.env = {**env, f'_regid{C.REG_THING}': which[0][1][2][1]}
            text = f'if({enc(rest[0])},{value},{_held(enc, flag)})'
        elif names == ['ACCUM', 'IF', 'SET', 'ACCUM', 'IF', 'GETXY', 'CLONE', 'ENDIF', 'ENDIF'] and len(test[1]) == 3 \
                and test[1][:2] == (('field', THING, F_WORN), '==') and body[5].args[0] == who:
            slot = C.static(test[1][2], env, chunk)
            give = C.unwrap(C.unwrap(body[3].args[0])[1][0])
            if slot not in HANDS or value != 1 or give[0] != 'call' or give[1].name != 'GIVE' \
                    or list(give[1].args) != [('num', 1), ('field', THING, C.F_ID), who, ('num', 9999)] \
                    or body[6].args[0] != ('field', THING, C.F_ID):
                return None
            enc.reads.add('@')
            ref = fields.ref_of(enc, who)
            if ref is None:
                return None
            text = f'dup({fields.doer(enc, ref)},{slot})'       # DS never clears the flag, and starts it at 0
        elif names == ['ACCUM', 'IF', 'SET', 'SET_OTHER', 'ENDIF'] and test[1][:2] == (('field', THING, F_WORN), '==') \
                and C.static(test[1][2], env, chunk) == 3 and value == 1:
            enc.reads.add('@')
            ref = fields.ref_of(enc, who)
            if ref is None:
                return None
            held = f'hold({fields.doer(enc, ref)},3)'
            acts = []
            for v, text in ((n, held), (flag, f'if({held},1,0)')):
                name = C.var_name(v[1], v[2], chunk)
                acts += R._call(enc, text, ctx) + [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","DSOV")']
            _computed(env, [C.var_key(n, chunk), C.var_key(flag, chunk)], stale)
            C.set_register(env, C.REG_THING, None)
            return acts, ch.false_target(ch.ins[k])
        else:
            return None
    except R._No:
        return None
    name, key = C.var_name(flag[1], flag[2], chunk), C.var_key(flag, chunk)
    acts = R._call(enc, text, ctx) + [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","DSOV")']
    _computed(env, [key], stale)
    C.set_register(env, C.REG_THING, None)
    env[C.var_key(n, chunk)] = C.OPAQUE
    return acts, ch.false_target(ch.ins[k])


def _held(enc, v):
    """What variable `v` holds now, as expression text."""
    x = C.static(v, enc.env, enc.chunk)
    return x if isinstance(x, int) else enc(v)


def _computed(env, keys, stale):
    """The variables `keys` get values only the game knows."""
    for key in keys:
        C._written(env, key)
        env.pop(key, None)
        env.pop(f'_sum{key}', None)
        if stale is not None:
            env[key] = stale


def step(ch, k, env, chunk, ctx, stale):
    """The walkers' step at the WHILE ch.ins[k]: (actions, the address behind the loop), env updated; None: no such loop,
    or a test the game cannot be asked. `stale` as in runtime.assign."""
    got = party(ch, k)
    if got is None:
        return pack_step(ch, k, env, chunk, ctx, stale)
    from translate import runtime as R
    found, it, done, end = got
    inner = {**env, f'_reg{C.REG_OTHER}': ME, 'getxy': ME, '_reg_getxy': ME}
    acts, sets = [], []
    for v, kind, x, tests, held in found:
        name = C.token_name(v[1], v[2], chunk) if kind == 'name' else C.var_name(v[1], v[2], chunk)
        enc = R._Encoder(inner, chunk, ctx)
        try:
            test = '1'
            for n, t in enumerate(tests):
                test = f'land({test},{enc(t)})' if n else enc(t)
        except R._No:
            return None
        if not name:
            return None
        if kind == 'name':
            acts += R._call(enc, f'name({name},{test})', ctx)
            continue
        text = f'party({test})'
        if held is None:                      # set further up: known here, or its global has it
            try:
                held = _held(enc, v)
            except R._No:
                return None
        text = f'if({text},{x},{held})' if kind == 'flag' else f'add({text},{held})' if held != 0 else text
        acts += R._call(enc, text, ctx) + [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","DSOV")']
        sets.append(C.var_key(v, chunk))
    _computed(env, sets, stale)
    C.clobber_registers(('call', ch.ins[k + 1].args[1][1]), env)
    C.set_register(env, C.REG_OTHER, None)
    for key in C.GETXY_KEYS:
        env.pop(key, None)
    for v, x in ((it, 9999), done):
        env[C.var_key(v, chunk)] = x
        acts.append(f'SetGlobal("{C.var_name(v[1], v[2], chunk)}","GLOBAL",{x})')
    return acts, end


def reroll(ch, k, env, chunk, ctx, stale):
    """`WHILE v == x: v = RAND(n)`: roll until it is something else than x (DS2 GPL 60@0x0301, the storyteller's next
    story). -> as step. In a dialog the loop would run in the speaker's script after the talk, behind what the talk does
    with v (task ds2-storyteller-random-story)."""
    test, body = ch.ins[k - 1], ch.ins[k + 1:k + 3]
    if test.name != 'ACCUM' or [i.name for i in body] != ['SET', 'WEND'] or ch.false_target(ch.ins[k]) != body[1].addr + body[1].size:
        return None
    e, v, roll = C.unwrap(test.args[0]), body[0].args[0], C.unwrap(body[0].args[1])
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] != '==' or C.unwrap(e[1][0]) != v or v[0] != 'var' or v[1] == 'gname' \
            or roll[0] != 'call' or roll[1].name != 'RAND' or has_call(e):
        return None
    n, name = C.static(roll[1].args[0], env, chunk), C.var_name(v[1], v[2], chunk)
    if not name or not isinstance(n, int) or n < 1:
        return None
    from translate import runtime as R
    enc = R._Encoder(env, chunk, ctx)
    try:
        text = f'reroll({_held(enc, v)},{enc(e[1][2])},{n})'
    except R._No:
        return None
    acts = R._call(enc, text, ctx) + [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","DSOV")']
    _computed(env, [C.var_key(v, chunk)], stale)
    return acts, ch.false_target(ch.ins[k])


def rise(ch, k, env, chunk, ctx):
    """`WHILE RANGE(gname[5], name(-X)) < r: <effect, sound>; TRANSFORM(gname[8], name(-Y))` with X scenery -> actions, or
    None. Every X within r cells of the party becomes a Y: DS2 GPL 188@0x0c16, the bones round the Draxan templar ("Arise,
    children!", task range-party-scenery-scripts). No actor has the bones' name, so an order to "DS<X>" reached nobody:
    Python finds the places (DSExpr._rise). The new ones share a name that finds the newest, so each gets the side that
    a REQUEST 18 behind the loops gives all of them before the next is made. The bones are painted: they stay."""
    from translate import actions as A
    from translate import runtime as R
    names = ['GETXY', 'REQUEST', 'SOUND', 'REQUEST', 'GETXY', 'WEND']
    test, body = ch.ins[k - 1], ch.ins[k + 1:k + 1 + len(names)]
    if C.GAME != 'ds2' or test.name != 'ACCUM' or [i.name for i in body] != names:
        return None
    e, effect, sound, change = C.unwrap(test.args[0]), body[1], body[2], body[3]
    other = ('var', 'gname', C.REG_OTHER)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] != '<' or C.static(effect.args[0], env, chunk) != 17 \
            or C.static(change.args[0], env, chunk) != 9 or tuple(C.unwrap(change.args[1])[:3]) != other:
        return None
    near, reach = C.unwrap(e[1][0]), C.static(e[1][2], env, chunk)
    if near[0] != 'call' or near[1].name != 'RANGE' or tuple(C.unwrap(near[1].args[0])[:3]) != ('var', 'gname', 5) \
            or not isinstance(reach, int):
        return None
    x, new, fx = C.unwrap(near[1].args[1]), A._static_object_id(change.args[2], env, chunk), \
        A._static_object_id(effect.args[1], env, chunk)
    if x[0] != 'name' or new is None or fx is None or ctx.placed_actor(abs(x[1])):
        return None
    enc = R._Encoder(env, chunk, ctx)
    try:
        text = f'rise({abs(x[1])},{reach},of({enc.point("Player1")}),{enc.geometry()})'
    except R._No:
        return None
    heard, why = A.map_action(sound, env, chunk, ctx)
    side = next((i for i in ch.ins[k:] if i.name == 'REQUEST' and C.static(i.args[0], env, chunk) == 18
                 and A._object_id(i.args[1]) == new), None)
    orders = A.map_action(side, dict(env), chunk, ctx)[0] if side else []
    orders = [a for a in orders if f'"DS{new}"' in a]
    if why:
        return None
    return R._call(enc, '|'.join([text, f'CreateVisualEffect("{ctx.effect(fx)}",[@])', *heard,
                                  f'CreateCreature("{ctx.creature(new)}",[@],0)', *orders]), ctx)


def has_call(x):
    """Does expression `x` hold a call (RAND, RANGE, a query)?"""
    return isinstance(x, (tuple, list)) and (x[:1] == ('call',) or any(has_call(y) for y in x))


def cell_loop(ch, start, wend, env, cid):
    """The loop start..wend only works cells and doors (LOOP_REQUESTS), its counters known here: DS2 GPL
    189@0x0185 and 188@0x07b6 do the 3x3 cells of a stone, GPL 27@0x01bf a row or column its caller names, GPL
    94@0x02e2 three doors with the guards behind them (its CALL_LOCAL). Walked in full, in a script and in a dialog;
    one pass per tick lost the counters (cut carries none of a loop) and did the first cell only
    (cell-loops-all-cells). Every value it reads must be a known number and come from no call, so each test of its
    WHILE is decided and it ends. A variable the body sets before anything else (GPL 74@0x11b8, each row's column) need
    not be known yet."""
    from translate.dlgbuild import DialogBuilder
    reads, todo, seen, own, first = set(), [(ch.at[start], ch.at[wend] + 1)], set(), set(), True
    while todo:
        lo, hi = todo.pop()
        for i in ch.ins[lo:hi]:
            if first and i.name == 'SET' and i.args[0][0] == 'var' and C.var_key(i.args[0], cid) not in reads \
                    and not has_call(i.args[-1:]):
                now = set()
                DialogBuilder._reads(i.args[-1:], cid, now)
                if C.var_key(i.args[0], cid) not in now:
                    own.add(C.var_key(i.args[0], cid))
            elif i.addr > start and i.name != 'WHILE':     # behind the loop's own ACCUM and WHILE
                first = False
            if i.name == 'REQUEST':
                if C.static(i.args[0], env, cid) not in LOOP_REQUESTS:
                    return False
                DialogBuilder._reads(i.args, cid, reads)
            elif i.name == 'CALL_LOCAL':
                at = ch.index(gplir.addr_of(i.args[0]))
                end = next((k for k in range(at, len(ch.ins)) if ch.ins[k].name == 'LOCAL_RET'), None) \
                    if at is not None else None
                if end is None:
                    return False
                if at not in seen:
                    seen.add(at); todo.append((at, end))
            elif i.name in ('ACCUM', 'SET', 'COMPARE'):
                if has_call(i.args[-1:]):
                    return False
                DialogBuilder._reads(i.args[-1:], cid, reads)
            elif i.name not in LOOP_FLOW and i.name not in INCDEC:
                return False
    reads = {k for k in reads - own if k[0] != 'gname'}    # an object register (REQUEST's `who`), no counter
    return bool(reads) and all(isinstance(env.get(k), int) for k in reads)
