"""Conditional assignments computed with instant actions, so that a dialog need not fork on them (gpl-sites-conditions).

    IF gflag[401]: lflag[2] = 1                        DS2 GPL 172@0x04c5, before Matthias's menu
    IF lflag[1] == 0 && .. : lflag[6] = 1              DS1 GPL 212@0x09b6, the last ring shown: the menu ends
    WHILE lnum[0] < 6: COMPARE RAND(6) .. lflag[n] = 1   DS2 GPL 248@0x218f, six random topics

Walked like any IF, n of them make 2^n transitions. A dialog too big for that had them run by a script once it was
closed (dlgbuild.call_script), so its menu showed every topic. IE has no conditional action, but a test of globals is
arithmetic on them: `x < k` is the sign bit of x - k, and every step is an instant action (dlginst.ids), done before the
next page is tested. The truth t (0 or 1) of the path then selects the value: v = v | t for a flag set to 1, otherwise
through the masks -t and t - 1.

What a trigger of the same transition asks about such a variable (`WHILE lflag[6] == 0` right after) is asked of the
condition instead, since triggers run before the actions: env['_cases<key>'] = ('cond', cases, old value), the last
assignment first (core.cases_formula -> cases_test). DialogBuilder.widen drops it: on the next page the global tells.
"""
import re

import gplir
from translate import core as C

TMP = 'DSCOND'                  # scratch globals: DSCOND0.. (conditions), DSCONDA/B/M (one assignment)
PURE = {'SOURCE_TRACE', 'SOURCE_LINE', 'LOG', 'LOCAL_SUB_TRACE', 'ENDIF'}
MAX_STEPS = 600                 # instructions of a region, its loops unrolled
MAX_ACTIONS = 600               # actions it may become (each transition into the page has them)
MAX_CASES = 4                   # assignments of one variable a test of the same transition is spelled out for
INCS = {'BYTE_INC': 1, 'WORD_INC': 1, 'LONG_INC': 1, 'BYTE_DEC': -1, 'WORD_DEC': -1, 'LONG_DEC': -1}
_LIT = re.compile(r'(Global|GlobalGT|GlobalLT|BitCheck)\("(\w+)","GLOBAL",(-?\d+)\)')
_NAME = re.compile(r'"(\w+)"')
NUMBERS = ('lflag', 'gflag', 'lnum', 'gnum', 'lbignum', 'gbignum')


class _No(Exception):
    """Not computable with variables alone."""


def _set(d, k):
    return f'SetGlobal("{d}","GLOBAL",{k})'


def _add(d, s):
    return f'AddGlobals("{d}","{s}")'


def _two(op, d, s):
    return f'{op}("{d}","GLOBAL","{s}","GLOBAL")'


def _sign(d):
    return f'GlobalShR("{d}","GLOBAL",31)'


def truth(f, dst, depth=0):
    """Actions leaving 1 in the global `dst` when formula `f` holds now, else 0. _No: `f` tests more than variables."""
    kind = f[0]
    if kind == 'const':
        return [_set(dst, int(bool(f[1])))]
    side = f'{TMP}{depth}'
    if kind == 'not':
        g = f[1]
        m = _LIT.fullmatch(g[1]) if g[0] == 'lit' else None
        if m and m[1] == 'Global':                             # x != k: the sign of (x - k) | (k - x)
            n, k = m[2], int(m[3])
            return [_set(dst, -k), _add(dst, n), _set(side, k), _two('GlobalSubGlobal', side, n),
                    _two('GlobalBOrGlobal', dst, side), _sign(dst)]
        return truth(g, side, depth + 1) + [_set(dst, 1), _two('GlobalSubGlobal', dst, side)]
    if kind in ('and', 'or'):
        out = truth(f[1][0], dst, depth)
        for g in f[1][1:]:
            out += truth(g, side, depth + 1) + [_two('GlobalBAndGlobal' if kind == 'and' else 'GlobalBOrGlobal', dst, side)]
        return out
    m = _LIT.fullmatch(f[1]) if kind == 'lit' else None
    if not m:
        raise _No(str(f[1]))
    n, k = m[2], int(m[3])
    if m[1] == 'Global':
        return truth(('not', f), side, depth + 1) + [_set(dst, 1), _two('GlobalSubGlobal', dst, side)]
    if m[1] == 'GlobalLT':
        return [_set(dst, -k), _add(dst, n), _sign(dst)]
    if m[1] == 'GlobalGT':
        return [_set(dst, k), _two('GlobalSubGlobal', dst, n), _sign(dst)]
    if k <= 0:
        raise _No('mask')
    bits = [_set(dst, 0), _add(dst, n), f'BitGlobal("{dst}","GLOBAL",{k},{C.BIT_MODES["&"]})']
    if k & (k - 1) == 0:
        return bits + ([f'GlobalShR("{dst}","GLOBAL",{k.bit_length() - 1})'] if k > 1 else [])
    return ([_set(side, 0), _add(side, n), f'BitGlobal("{side}","GLOBAL",{k},{C.BIT_MODES["&"]})',
             _set(dst, 0), _two('GlobalSubGlobal', dst, side), _sign(dst)])


def is_cond(v):
    return isinstance(v, tuple) and v[:1] == ('cond',)


def _marks(env):
    return [k for k, v in env.items() if isinstance(k, str) and k.startswith('_cases') and is_cond(v)]


def _var_of(env, mark):
    return next((k for k in env if isinstance(k, tuple) and f'_cases{k}' == mark), None)


def settle(env):
    """env once the actions have run (the next page): the globals hold what was assigned under a condition."""
    marks = _marks(env)
    if not marks:
        return env
    gone = set(marks)
    for m in marks:
        k = _var_of(env, m)
        if k is not None and env[k] is C.OPAQUE:
            gone |= {k, f'_sum{k}'}
    return {k: v for k, v in env.items() if k not in gone}


def marked(env, chunk):
    """The globals of the variables whose tests read the condition: a trigger may ask about them although they are
    written by the same transition (dlgbuild.branch)."""
    marks = _marks(env)
    if not marks:
        return frozenset()
    keys = [k for k in (_var_of(env, m) for m in marks) if k is not None]
    return frozenset(C.var_name(k[0], k[1], k[2] if len(k) > 2 else chunk) for k in keys)


def untold(menu, env, chunk, writes):
    """Does an entry of the first page's MENU read a variable that only this module's actions, still to run, compute?"""
    late = {n for n in writes if n not in marked(env, chunk)}
    return bool(late) and any(C.var_name(v[1], v[2], chunk) in late and C.var_key(v, chunk) not in env
                              for _, _, cond in menu.extra['entries'] for v in C._vars_in(cond))


def cases_test(rid, op, c):
    """`v op c` for v with the marker `rid` -> formula on what the triggers of this transition see."""
    _, cases, old = rid
    hit = C._CMP[op]
    if isinstance(old, int):
        f = ('const', bool(hit(old, c)))
    else:
        f = C.scratch_formula(old, None, op, c)                # the variable's global, before this transition's actions
    for g, val in reversed(cases):
        f = ('or', [('and', [g, ('const', bool(hit(val, c)))]), ('and', [('not', g), f])])
    return C.simplify(f)


class _Region:
    """The text-free code from `start` to `stop`, run under a condition known only in the game."""

    def __init__(self, dlg, chunk, stop, env, pending, writes):
        self.dlg, self.chunk, self.stop = dlg, chunk, stop
        self.pending = pending          # globals the transition's actions write before: no trigger sees their new value
        self.now = {k: v for k, v in settle(env).items()}      # what is known when the actions run
        self.then = dict(env)           # ... and to the triggers of this transition (with the markers)
        self.acts, self.steps, self.temps, self.writes = [], 0, 0, writes
        self.marks = {}                 # key -> [(formula, value)], None: no test of this transition can tell

    # ------------------------------------------------------------ conditions
    def temp(self):
        self.temps += 1
        return f'{TMP}T{self.temps}'

    def test(self, e, path):
        """The condition `e` below `path` -> path (global name or None: always, formula for the triggers or None),
        or a bool when known."""
        try:
            f = C.simplify(C.formula(e, self.now, self.chunk))
        except (C.Untranslatable, C.NeedsCut) as ex:
            raise _No(str(ex)) from None
        if f[0] == 'const':
            return bool(f[1])
        try:
            g = C.simplify(C.formula(e, self.then, self.chunk))
            text = C.formula_text(g)
            if any(f'"{n}"' in text for n in self.pending) or 'DSCOND' in text:
                g = None
        except (C.Untranslatable, C.NeedsCut):
            g = None
        return self.under(path, f, g)

    def under(self, path, f, g):
        t = self.temp()
        self.acts += truth(f, t)
        if path[0]:
            self.acts.append(_two('GlobalBAndGlobal', t, path[0]))
        both = None if g is None or path[0] and path[1] is None else \
            C.simplify(('and', [path[1], g])) if path[0] else g
        return t, both

    def other(self, path, taken):
        """The path on which `taken`, a part of `path`, does not hold."""
        t = self.temp()
        if path[0]:
            self.acts += [_set(t, 0), _add(t, path[0]), _two('GlobalSubGlobal', t, taken[0])]
        else:
            self.acts += [_set(t, 1), _two('GlobalSubGlobal', t, taken[0])]
        g = None if taken[1] is None or path[0] and path[1] is None else \
            C.simplify(('and', ([path[1]] if path[0] else []) + [C.negate(taken[1])]))
        return t, g

    # ------------------------------------------------------------ assignments
    def target(self, tgt):
        if tgt[0] != 'var' or tgt[1] not in NUMBERS:
            raise _No('target')
        name, key = C.var_name(tgt[1], tgt[2], self.chunk), C.var_key(tgt, self.chunk)
        if name is None or name in (self.dlg.ctx.times or ()) or any(
                f'{p}{key}' in self.now for p in ('_clock', '_srch', '_lin', '_count', '_counted')):
            raise _No('target')
        old = self.now.get(key)
        if old is C.OPAQUE or old is C.STALE or isinstance(old, tuple) and not C.is_bits(old) or isinstance(old, str):
            raise _No('old value')
        self.writes.add(key)
        return name, key, old

    def known(self, key, v):
        for env in (self.now, self.then):
            C._written(env, key)
            env[key] = v
        self.marks.pop(key, None)

    def changed(self, name, key, old, path, val):
        """The variable got `val` (None: something else) on `path` only."""
        cases = self.marks.get(key, [])
        if key not in self.marks:
            m = None if isinstance(old, int) else self.then.get(f'_cases{key}')
            cases = list(m[1]) if is_cond(m) else []
            if is_cond(m):
                old = m[2]
            elif not isinstance(old, int) and (key in self.then or name in self.pending):
                cases = None                                   # its global has a write waiting already
            self.marks[key] = cases
            self.old = {**getattr(self, 'old', {}), key: old if isinstance(old, int) else name}
        if cases is not None:
            cases = None if val is None or path[1] is None or len(cases) >= MAX_CASES else [(path[1], val), *cases]
        self.marks[key] = cases
        for env in (self.now, self.then):
            C._written(env, key)
            env.pop(key, None)
        self.then[key] = C.OPAQUE
        if cases is not None:
            self.then[f'_cases{key}'] = ('cond', C.hashable(tuple(cases)), self.old[key])

    def store(self, tgt, val, path):
        """tgt = val on `path`, val a constant."""
        name, key, old = self.target(tgt)
        val = int(val)
        if not path[0]:
            self.acts.append(_set(name, val))
            return self.known(key, val)
        if isinstance(old, int):
            if old == val:
                return None
            self.acts.append(_set(name, old))                  # known here, perhaps never stored
        t, a, m = path[0], f'{TMP}A', f'{TMP}M'
        flag = tgt[1] in ('lflag', 'gflag')
        if flag and val == 1:
            self.acts.append(_two('GlobalBOrGlobal', name, t))
        else:
            self.acts += [_set(m, -1), _add(m, t), _two('GlobalBAndGlobal', name, m)]       # t - 1: keep unless t
            if val:
                self.acts += [_set(m, 0), _two('GlobalSubGlobal', m, t), _set(a, val),
                              _two('GlobalBAndGlobal', a, m), _two('GlobalBOrGlobal', name, a)]
        self.changed(name, key, old, path, val)

    def bits(self, tgt, op, k, path):
        """tgt = tgt | k, tgt &~ k on `path`."""
        name, key, old = self.target(tgt)
        if isinstance(old, int):
            new = old | k if op == '|' else old & ~k
            return self.store(tgt, new, path)
        if not path[0]:
            raise _No('plain bits')
        a, m = f'{TMP}A', f'{TMP}M'
        self.acts += [_set(m, 0), _two('GlobalSubGlobal', m, path[0]), _set(a, k), _two('GlobalBAndGlobal', a, m),
                      _two('GlobalBOrGlobal', name, a)]
        if op == '&~':
            self.acts.append(_two('GlobalSubGlobal', name, a))
        self.changed(name, key, old, path, None)

    def step(self, tgt, d, path):
        name, key, old = self.target(tgt)
        if isinstance(old, int) and not path[0]:
            self.acts.append(_set(name, old + d))
            return self.known(key, old + d)
        a, m = f'{TMP}A', f'{TMP}M'
        if isinstance(old, int):
            self.acts.append(_set(name, old))
        if path[0]:
            self.acts += [_set(m, 0), _two('GlobalSubGlobal', m, path[0]), _set(a, d), _two('GlobalBAndGlobal', a, m)]
        else:
            self.acts.append(_set(a, d))
        self.acts.append(_add(name, a))
        self.changed(name, key, old, path, None)

    def assign(self, tgt, val, path):
        v = C.static(val, self.now, self.chunk)
        if isinstance(v, int):
            return self.store(tgt, v, path)
        u = C.unwrap(val)
        if u[0] == 'bin' and len(u[1]) == 3 and u[1][1] in ('|', '&~') and C.unwrap(u[1][0]) == tgt:
            k = C.static(u[1][2], self.now, self.chunk)
            if isinstance(k, int) and k >= 0:
                return self.bits(tgt, u[1][1], int(k), path)
        src = truth_source(u)
        if src is None or tgt[0] != 'var' or tgt[1] not in ('lflag', 'gflag'):
            raise _No('value')
        yes = self.test(src, path)                             # a flag, or 1 minus one: 1 where it is not 0
        if isinstance(yes, bool):
            return self.store(tgt, int(yes), path)
        no = self.other(path, yes)
        self.store(tgt, 1, yes)
        return self.store(tgt, 0, no)

    # ------------------------------------------------------------ control flow
    def block(self, chunk, addr, stop, path, depth=0):
        """Run from addr to `stop`, or to the routine's end (stop None)."""
        acc, cmp = self.then.get('accum', ('num', 0)), []
        ch = self.dlg.chunk(chunk)
        while addr != stop:
            self.steps += 1
            if self.steps > MAX_STEPS or len(self.acts) > MAX_ACTIONS or depth > 12:
                raise _No('too long')
            k = ch.index(addr)
            if k is None:
                raise _No('address')
            ins = ch.ins[k]
            n, nxt = ins.name, addr + ins.size
            if n in PURE:
                addr = nxt; continue
            if n == 'ACCUM':
                acc = ins.args[0]; addr = nxt; continue
            if n == 'WHILE':
                go = self.test(acc, path)
                if not isinstance(go, bool):
                    raise _No('loop')
                addr = nxt if go else ch.false_target(ins); continue
            if n in ('WEND', 'JUMP'):
                addr = gplir.addr_of(ins.args[0]); continue
            if n == 'IF':
                raw = gplir.addr_of(ins.args[0])
                j = ch.index(raw)
                end, other = raw, None
                if j is not None and ch.ins[j].name == 'ELSE':
                    end, other = gplir.addr_of(ch.ins[j].args[0]), raw + ch.ins[j].size
                yes = self.test(acc, path)
                if yes is True:
                    self.block(chunk, nxt, raw, path, depth + 1)
                elif yes is False:
                    if other is not None:
                        self.block(chunk, other, end, path, depth + 1)
                else:
                    no = self.other(path, yes) if other is not None else None
                    self.block(chunk, nxt, raw, yes, depth + 1)
                    if no:
                        self.block(chunk, other, end, no, depth + 1)
                addr = end; continue
            if n == 'COMPARE':
                cmp.append(self.compare(ins.args[0], path)); addr = nxt; continue
            if n in ('IFCOMPARE', 'ORELSE') and cmp:
                end = gplir.addr_of(ins.args[1] if n == 'IFCOMPARE' else ins.args[0])
                e, rest, done = cmp[-1]
                if done:
                    addr = end; continue
                if n == 'ORELSE':
                    self.block(chunk, nxt, end, rest, depth + 1)
                    addr = end; continue
                yes = self.case(e, ins.args[0], rest)
                if yes is True:
                    cmp[-1] = (e, rest, True)
                    self.block(chunk, nxt, end, rest, depth + 1)
                elif yes is not False:
                    cmp[-1] = (e, self.other(rest, yes), False)
                    self.block(chunk, nxt, end, yes, depth + 1)
                addr = end; continue
            if n == 'CMPEND' and cmp:
                cmp.pop(); addr = nxt; continue
            if n == 'CALL_LOCAL':
                self.block(chunk, gplir.addr_of(ins.args[0]), None, path, depth + 1); addr = nxt; continue
            if n in ('LOCAL_RET', 'END_FUNCTION') and stop is None:
                return
            if n == 'SET':
                self.assign(*ins.args, path); addr = nxt; continue
            if n in INCS:
                self.step(ins.args[0], INCS[n], path); addr = nxt; continue
            raise _No(n)

    def compare(self, e, path):
        """COMPARE(e): (expression, or the global its roll went to; path of the cases left; one taken for sure)."""
        n = C._rand(C.unwrap(e))
        if n:
            t = self.temp()                                    # a roll of its own (the Plus form: core->Roll); without
            self.acts.append(f'SetGlobalRandom("{t}","GLOBAL",1,{n},-1)')         # it all read one roll per pass
            return t, path, False
        return e, path, False

    def case(self, e, val, path):
        if isinstance(e, str):
            c = C.static(val, self.now, self.chunk)
            if not isinstance(c, int):
                raise _No('case')
            return self.under(path, ('lit', f'Global("{e}","GLOBAL",{c})'), None)
        return self.test(('bin', (e, '==', val)), path)


def truth_source(u):
    """`flag` or `1 - flag` -> the condition under which it is 1, else None."""
    u = C.unwrap(u)
    if u[0] == 'var' and u[1] in ('lflag', 'gflag'):
        return u
    if u[0] == 'bin' and len(u[1]) == 3 and u[1][0] == ('num', 1) and u[1][1] == '-':
        x = C.unwrap(u[1][2])
        if x[0] == 'var' and x[1] in ('lflag', 'gflag'):
            return ('bin', (x, '==', ('num', 0)))
    return None


def _finish(r, env, acts0):
    then = r.then
    then['accum'] = env.get('accum', ('num', 0)); then.pop('accumv', None)
    for key in r.marks:                                        # no test of this transition can tell: the page after it
        if f'_cases{key}' not in then:
            then.pop(key, None)
        else:
            then[f'_sum{key}'] = True
    env.clear(); env.update(then)
    return r.acts


def region(dlg, chunk, start, stop, env, actions):
    """The text-free code from `start` to `stop` -> the actions that do it (env: what is known after it), or None."""
    pending = {m for a in actions for m in _NAME.findall(a) if m != 'GLOBAL'} if actions else set()
    r = _Region(dlg, chunk, stop, env, pending, set())
    try:
        r.block(chunk, start, stop, (None, None))
    except _No:
        return None
    if not r.acts and not r.marks:
        return []
    return _finish(r, env, actions)


def flag_assign(dlg, tgt, val, env, chunk, actions):
    """`v = 1 - f`, `v = f` of flags whose value is known only in the game -> actions, or None."""
    if tgt[0] != 'var' or tgt[1] not in ('lflag', 'gflag') or truth_source(val) is None:
        return None
    pending = {m for a in actions for m in _NAME.findall(a) if m != 'GLOBAL'}
    env2 = {k: v for k, v in env.items() if k != C.var_key(tgt, chunk) or v is not C.OPAQUE}   # overwritten anyway
    r = _Region(dlg, chunk, None, env2, pending, set())
    try:
        r.assign(tgt, val, (None, None))
    except _No:
        return None
    return _finish(r, env, actions)


def silent(dlg, chunk, k, tgt):
    """Is the IF at instruction k only assignments (cached on the chunk)? The cheap check before `region`."""
    ch = dlg.chunk(chunk)
    cache = ch.__dict__.setdefault('_condstore', {})
    key = (k, tgt)
    if key not in cache:
        end = gplir.addr_of(ch.ins[k].args[0])
        j = ch.index(end)
        if j is not None and ch.ins[j].name == 'ELSE':
            end = gplir.addr_of(ch.ins[j].args[0])
        ok = PURE | {'ACCUM', 'IF', 'ELSE', 'SET', 'COMPARE', 'IFCOMPARE', 'ORELSE', 'CMPEND', *INCS}
        cache[key] = end if all(x.name in ok for x in ch.ins[k + 1:] if x.addr < end) else None
    return cache[key]
