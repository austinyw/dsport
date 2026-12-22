"""DS2's "Who will ...?" menu of party members (GPL 165, the Cup of Life and its font; task ds2-cup-of-life).

Two loops over GETPARTY make it. `fill_loop` copies each member's name into an lstr and its id into an lnum, the n-th
member into the n-th pair; the MENU offers the pairs whose lnum is not 0. `pick_loop` walks the party again to the
member whose id the reply chose and makes it gname[12] (SET_OTHER). Walked instruction by instruction neither has an
IE form (an object id of a party member is no number a script can hold), so each loop is one step for the walkers
(bafbuild._run, dlgbuild.walk). It leaves markers in the static environment, which core.static reads as unknown:

  ('pc', n)    PlayerN: the n-th name (core.print_text: its token) or id (`!= 0`: PlayerN exists)
  ('pcs',)     the number of members (core.formula: tests on it become Exists(PlayerN))

A third loop of GPL 165 (`return_loop`) searches the packs for the cup when it goes back into the font.
"""
from translate import core as C

PICKED = '_partymenu'               # env: a party menu ran on this path (bafbuild.cut keeps its gname[12])


def _member(e, field):
    """`e` is field `field` of gname[8], GETPARTY's member."""
    e = C.unwrap(e)
    return e[0] == 'field' and e[1] == ('special', 0x20 + C.REG_OTHER) and C.fpath(e) == field


def _call(e, name):
    e = C.unwrap(e)
    return e[1].args if e[0] == 'call' and e[1].name == name else None


def _is_var(e, kind):
    return e[0] == 'var' and e[1] == kind


def _head(ins):
    """The loop's start `it = GETPARTY(it); IF it != 9999` -> `it`, else None."""
    if [i.name for i in ins[:4]] != ['WHILE', 'SET', 'ACCUM', 'IF']:
        return None
    it, val = ins[1].args
    got = _call(val, 'GETPARTY')
    if got is None or C.unwrap(got[0]) != it or C.unwrap(ins[2].args[0]) != ('bin', (it, '!=', ('num', 9999))):
        return None
    return it


def _tail(ins):
    """The loop's end `ELSE flag = 0; ENDIF; WEND` -> (flag, the address after the loop), else None."""
    if [i.name for i in ins[:4]] != ['ELSE', 'SET', 'ENDIF', 'WEND'] or ins[1].args[1] != ('num', 0):
        return None
    return ins[1].args[0], ins[3].addr + ins[3].size


def fill_loop(ch, k):
    """The WHILE at ch.ins[k] fills a menu -> (it, flag, counter, [(n, lstr, lnum)], the address after it)."""
    ins = ch.ins[k:k + 60]
    it = _head(ins)
    if it is None or len(ins) < 7 or ins[4].name != 'WORD_INC' or ins[5].name != 'COMPARE' \
            or C.unwrap(ins[5].args[0]) != ins[4].args[0]:
        return None
    slots, j = [], 6
    while [i.name for i in ins[j:j + 3]] == ['IFCOMPARE', 'STRING_COPY', 'SET']:
        n, (text, name), (num, val) = ins[j].args[0], ins[j + 1].args, ins[j + 2].args
        oid = _call(val, 'NAMETONUM')
        if n[0] != 'num' or not _is_var(text, 'lstr') or not _is_var(num, 'lnum') or oid is None \
                or not _member(name, (C.PLAYER_NAME_FIELD,)) or not _member(oid[0], C.F_ID):
            return None
        slots.append((n[1], text, num)); j += 3
    tail = _tail(ins[j + 1:]) if j < len(ins) and ins[j].name == 'CMPEND' else None
    return (it, tail[0], ins[4].args[0], slots, tail[1]) if slots and tail else None


def pick_loop(ch, k):
    """The WHILE at ch.ins[k] looks for the chosen member -> (it, flag, the chosen id's variable, end address)."""
    ins = ch.ins[k:k + 14]
    it = _head(ins)
    if it is None or [i.name for i in ins[4:9]] != ['ACCUM', 'IF', 'SET', 'SET_OTHER', 'ENDIF']:
        return None
    test, tail = C.unwrap(ins[4].args[0]), _tail(ins[9:])
    if tail is None or test[0] != 'bin' or len(test[1]) != 3 or test[1][1] != '==' \
            or C.unwrap(ins[7].args[0]) != ('var', 'gname', C.REG_OTHER):
        return None
    who = _call(test[1][2], 'NUMTONAME')
    if who is None or not _member(test[1][0], C.F_ID) or not _is_var(C.unwrap(who[0]), 'lnum'):
        return None
    return it, tail[0], C.unwrap(who[0]), tail[1]


def return_loop(ch, k):
    """The WHILE at ch.ins[k] searches each member's pack (SETTHING) for a charged item (core.FIELD7_CHARGED) and
    reads its counter: GPL 165@0x0582 -> (it, flag, item id, the counter's variable, end address), else None."""
    ins = ch.ins[k:k + 40]
    it = _head(ins)
    tail = next((t for j in range(4, len(ins)) if ins[j].name == 'ELSE' and (t := _tail(ins[j:]))), None)
    if it is None or tail is None:
        return None
    body = [i for i in ins if i.addr < tail[1]]
    thing = ('special', 0x2b)                              # what SETTHING found
    ids = [t[1][2][1] for i in body if i.name == 'ACCUM' and (t := C.unwrap(i.args[0]))[0] == 'bin' and len(t[1]) == 3
           and t[1][0][:2] == ('field', thing) and t[1][1] == '==' and t[1][2][0] == 'name']
    count = [i.args[0] for i in body if i.name == 'SET' and i.args[1][:2] == ('field', thing)
             and C.fpath(i.args[1]) == C.F_DS2_FIELD7]
    if len(ids) != 1 or len(count) != 1 or abs(ids[0]) not in C.FIELD7_CHARGED:
        return None
    return it, tail[0], abs(ids[0]), count[0], tail[1]


def step(ch, k, env, chunk):
    """The walkers' step at the WHILE ch.ins[k]: (actions, the address after the loop, what is left out or None), env
    updated; None: any other loop. The loops end with `it` = 9999 or the member, and `flag` = 0."""
    if C.GAME != 'ds2':
        return None
    back, fill, acts, why = return_loop(ch, k), fill_loop(ch, k), [], None
    if back:
        it, flag, oid, count, end = back
        name = C.var_name(count[1], count[2], chunk)
        env[C.var_key(count, chunk)] = C.OPAQUE
        acts = [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","{C.field7_name(oid)}")']
        why = 'the day the font is full again'
    elif fill:
        it, flag, count, slots, end = fill
        env[C.var_key(count, chunk)] = ('pcs',)
        for n, text, num in slots:
            env[C.var_key(text, chunk)] = env[C.var_key(num, chunk)] = ('pc', n)
        C.set_register(env, C.REG_OTHER, None)
    else:
        pick = pick_loop(ch, k)
        m = env.get(C.var_key(pick[2], chunk)) if pick else None
        if not is_member(m):
            return None
        it, flag, _, end = pick
        C.set_register(env, C.REG_OTHER, f'Player{m[1]}')
        C.set_register(env, C.REG_OTHER1, f'Player{m[1]}')
    env[PICKED] = True
    for v, x in ((it, 9999), (flag, 0)):
        env[C.var_key(v, chunk)] = x
        acts.append(f'SetGlobal("{C.var_name(v[1], v[2], chunk)}","GLOBAL",{x})')
    return acts, end, why


def is_member(v):
    return isinstance(v, tuple) and v[:1] == ('pc',)


def is_marker(v):
    return isinstance(v, tuple) and v[:1] in (('pc',), ('pcs',))


def copy(tgt, val, env, chunk):
    """`v = u` with u a member marker: v is that member too. True when it was one."""
    u = C.unwrap(val)
    m = env.get(C.var_key(u, chunk)) if u[0] == 'var' and tgt[0] == 'var' else None
    if not is_member(m):
        return False
    env[C.var_key(tgt, chunk)] = m
    return True


def seeds(env):
    """What a dialog that a script starts between the loops and the menu must know: the markers, and the script's
    lflags (GPL 165's lflag[1]: nobody chosen)."""
    marks = {k: v for k, v in env.items() if is_marker(v)}
    return {**marks, **{k: v for k, v in env.items() if k[0] == 'lflag' and type(v) is int}} if marks else {}


def token_actions(env):
    """SetTokenObject of each member name the environment holds (instant: before the menu's text expands)."""
    return [f'SetTokenObject("{C.PARTY_NAME_TOKEN}{n}",Player{n})'
            for n in sorted({v[1] for k, v in env.items() if is_member(v) and k[0] == 'lstr'})]


def formula(e, env, chunk):
    """A test of a marker against a constant -> formula over Exists(PlayerN), None: no marker in it."""
    e = C.unwrap(e)
    if e[0] == 'var':
        e = ('bin', (e, '!=', ('num', 0)))
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][0][0] != 'var':
        return None
    m, op, c = env.get(C.var_key(e[1][0], chunk)), e[1][1], C.static(e[1][2], env, chunk)
    if not is_marker(m) or not isinstance(c, int):
        return None
    here = lambda n: ('const', n < 1) if n < 1 or n > len(C.PARTY_SLOTS) else ('lit', f'Exists(Player{n})')
    if m[0] == 'pc':
        if c != 0 or op not in ('==', '!='):
            return None
        return here(m[1]) if op == '!=' else ('not', here(m[1]))
    at_least = {'>=': c, '>': c + 1, '<': c, '<=': c + 1}
    if op in at_least:
        f = here(at_least[op])
        return f if op in ('>=', '>') else C.simplify(('not', f))
    f = C.simplify(('and', [here(c), ('not', here(c + 1))]))
    return f if op == '==' else C.simplify(('not', f)) if op == '!=' else None
