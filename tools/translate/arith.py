"""Arithmetic on variables whose values are known only in the game, with GemRB's variable actions (gpl-sites-conditions).

`lnum[2] = (gnum[14] * 5) + lnum[1]`, `lnum[0] *= RAND(3) + 1`, `v = u` in a dialog that left out its variable copies
(core.copy_set): the value is computed in the target's global, step by step, left to right as the engine does. This is
the last resort before the TODO, after everything that also remembers something about the value; a later test reads the
global (scripts: STALE, a cut; dialogs: a page of its own when the same transition asks, dlgbuild.branch).

Not here: a product or a quotient of two unknown values, a division by a number that is no power of two, and what only
the engine knows (cells, distances, stats, counts of items).
"""
from translate import core as C

TMP = 'DSARI'                   # + depth: a part of a value while it is combined
TARGETS = ('gnum', 'lnum', 'gbignum', 'lbignum')
STEPS = {f'{w}{o}=': o for w in ('BYTE', 'WORD', 'LONG') for o in '+-*/'}
HALF = 1 << 30                  # GlobalShR is unsigned: a negative number is moved above 0 first
MAX_FACTOR = 1 << 16


class _No(Exception):
    pass


def _set(d, k):
    return f'SetGlobal("{d}","GLOBAL",{k})'


def _add(d, s):
    return f'AddGlobals("{d}","{s}")'


def _sub(d, s):
    return f'GlobalSubGlobal("{d}","GLOBAL","{s}","GLOBAL")'


def _const(v):
    return isinstance(v, int)


def held(e, env, chunk):
    """Does the variable's global hold its value once the actions queued so far have run?"""
    key = C.var_key(e, chunk)
    w = env.get(key)
    if any(f'{p}{key}' in env for p in ('_clock', '_srch', '_lin', '_count', '_counted', '_save')):
        return False
    if w is C.OPAQUE:                              # written all the same: a sum, a copy, a roll
        return any(f'{p}{key}' in env for p in ('_sum', '_copyu', '_randx'))
    return not isinstance(w, (str, tuple)) or C.is_bits(w) or C.is_flag(w)


def times(dst, k, side):
    """dst = dst * k (k a constant)."""
    if k == 0:
        return [_set(dst, 0)]
    n = abs(k)
    if n > MAX_FACTOR:
        raise _No('factor')
    out = []
    if n & (n - 1):
        out = [_set(side, 0), _add(side, dst)]
        for b in bin(n)[3:]:                       # from the highest bit down: double, and add where the bit is set
            out += [f'GlobalShL("{dst}","GLOBAL",1)'] + ([_add(dst, side)] if b == '1' else [])
    elif n > 1:
        out = [f'GlobalShL("{dst}","GLOBAL",{n.bit_length() - 1})']
    return out if k > 0 else out + negate(dst, side)


def negate(dst, side):
    return [_set(side, 0), _sub(side, dst), _set(dst, 0), _add(dst, side)]


def over(dst, k, side):
    """dst = dst / k, cut toward 0 like idiv; k a power of two."""
    if k <= 0 or k & (k - 1) or k > 1 << 15:
        raise _No('divisor')
    n = k.bit_length() - 1
    if not n:
        return []
    return ([_set(side, 0), _add(side, dst), f'GlobalShR("{side}","GLOBAL",31)'] + times(side, k - 1, side + 'B')
            + [_add(dst, side), _set(side, HALF), _add(dst, side), f'GlobalShR("{dst}","GLOBAL",{n})',
               _set(side, -(HALF >> n)), _add(dst, side)])


def value(e, dst, env, chunk, depth=0):
    """Actions that leave the value of `e` in the global `dst`."""
    e = C.unwrap(e)
    v = C.static(e, env, chunk)
    if _const(v):
        return [_set(dst, int(v))]
    if e[0] == 'var':
        name = C.var_name(e[1], e[2], chunk) if e[1] in TARGETS + ('gflag', 'lflag') else None
        if name is None or not held(e, env, chunk):
            raise _No('variable')
        return [] if name == dst else [_set(dst, 0), _add(dst, name)]
    n = C._rand(e)
    if n:                                          # Roll(1, n, -1): each its own (without Plus they share one a pass)
        return [f'SetGlobalRandom("{dst}","GLOBAL",1,{n},-1)']
    if e[0] != 'bin' or len(e[1]) < 3:
        raise _No('part')
    items, side = list(e[1]), f'{TMP}{depth}'
    if _const(C.static(items[0], env, chunk)) and items[1] in ('+', '*') and len(items) == 3:
        items.reverse()                            # `2 * gflag[93]`
    out = value(items[0], dst, env, chunk, depth)
    for op, r in zip(items[1::2], items[2::2]):
        k = C.static(r, env, chunk)
        if _const(k):
            k = int(k)
            if op in ('+', '-'):
                if k:
                    out += [_set(side, k if op == '+' else -k), _add(dst, side)]
            elif op == '*':
                out += times(dst, k, side)
            elif op == '/':
                out += over(dst, k, side)
            elif op in C.BIT_MODES:
                out.append(f'BitGlobal("{dst}","GLOBAL",{k},{C.BIT_MODES[op]})')
            else:
                raise _No(op)
            continue
        if op not in ('+', '-', '&', '|', '&~'):
            raise _No(op)
        out += value(r, side, env, chunk, depth + 1)
        if op == '+':
            out.append(_add(dst, side))
        elif op == '-':
            out.append(_sub(dst, side))
        else:
            fn = 'GlobalBAndGlobal' if op == '&' else 'GlobalBOrGlobal'
            out.append(f'{fn}("{dst}","GLOBAL","{side}","GLOBAL")')
            if op == '&~':                         # (a | b) - b
                out.append(_sub(dst, side))
    return out


def store(tgt, val, env, chunk, ctx, unknown):
    """`tgt = val` -> actions, or None. `unknown`: C.STALE in scripts, None in dialogs (nothing known, a write waits)."""
    if tgt[0] != 'var' or tgt[1] not in TARGETS:
        return None
    name, key = C.var_name(tgt[1], tgt[2], chunk), C.var_key(tgt, chunk)
    clocks = getattr(ctx, 'times', None) or ()
    if name is None or name in clocks or any(C.var_name(v[1], v[2], chunk) in clocks for v in C._vars_in(val)):
        return None
    v = C.static(val, env, chunk)
    if _const(v):                                  # `lbignum[0] *= -1` of a known 50
        C._written(env, key)
        for p in ('_sum', '_save', '_lin'):
            env.pop(f'{p}{key}', None)
        env[key] = int(v)
        return [_set(name, int(v))]
    try:
        first = C.unwrap(val)
        while first[0] == 'bin':
            first = C.unwrap(first[1][0])
        own = [v for v in C._vars_in(val) if tuple(v[:3]) == tuple(tgt[:3])]
        if not own or len(own) == 1 and tuple(first[:3]) == tuple(tgt[:3]) and not _const(C.static(tgt, env, chunk)):
            acts = value(val, name, env, chunk)
        else:                                      # v is read after its first write: build it aside
            acts = value(val, f'{TMP}V', env, chunk) + [_set(name, 0), _add(name, f'{TMP}V')]
    except _No:
        return None
    C._written(env, key)
    for p in ('_sum', '_save', '_lin'):
        env.pop(f'{p}{key}', None)
    env.pop(key, None)
    if unknown is not None:
        env[key] = unknown
    if not any(a.startswith(('AddGlobals', 'GlobalS', 'GlobalB')) and a.split('"')[1] == name for a in acts):
        acts += [_set(f'{TMP}V', 0), _add(name, f'{TMP}V')]        # a write dlgbuild.arithmetic_writes knows
    return acts


def step(ins, env, chunk, ctx):
    """`v += x`, `v *= x`, ... -> actions, or None."""
    op = STEPS.get(ins.name)
    if op is None or len(ins.args) != 2:
        return None
    v, x = ins.args
    return store(v, ('bin', (v, op, ('bin', (x,)) if x[0] == 'bin' else x)), env, chunk, ctx,
                 C.STALE if '_door' in env else None)
