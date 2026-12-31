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
MAX_PASSES = 8                  # of a loop whose counter starts at a value known only in the game (counted)
MAX_CASES = 4                   # assignments of one variable a test of the same transition is spelled out for
INCS = {'BYTE_INC': 1, 'WORD_INC': 1, 'LONG_INC': 1, 'BYTE_DEC': -1, 'WORD_DEC': -1, 'LONG_DEC': -1}
_LIT = re.compile(r'(Global|GlobalGT|GlobalLT|BitCheck)\("(\w+)","GLOBAL",(-?\d+)\)')
_NAME = re.compile(r'"(\w+)"')
NUMBERS = ('lflag', 'gflag', 'lnum', 'gnum', 'lbignum', 'gbignum')


# IFs whose body always goes to a script (call_if), whatever the dialog's size: the five city events the Tyr caravan's
# "Yes" ends (one reply of 3,425 branch combinations; forked, each test doubles them)
CALLED_IFS = {('ds2', 137): (0x0ee5, 0x0eff, 0x0f19, 0x0f3c, 0x0f6b)}
# IFs that never do, however big the dialog: the very next test asks for what the body sets, before a script could run it
# (is the liar's charisma above 17? The wagon master hears a magnificent tale or a farfetched one)
# The DS2 carrier also needs its guard in the dialog. A script can claim the
# order in the wrong cave during travel, leaving the destination empty.
FORKED_IFS = {('ds1', 24): (0x064c,), ('ds2', 244): (0x0978,)}
# Ptar's nested RANGE selects gname[8] for the field 25 load and store. Even with an empty
# inner IF, only walking its ACCUM on the taken branch replaces 139 with 445.
REGISTER_IFS = {('ds2', 46): (0x1f6a, 0x204f)}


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
        self.now = dict(settle(env))    # what is known when the actions run
        for k in [k for k, v in self.now.items() if v is C.OPAQUE and f'_sum{k}' in self.now]:
            del self.now[k], self.now[f'_sum{k}']              # a sum the actions before stored in its global
        self.then = dict(env)           # ... and to the triggers of this transition (with the markers)
        self.acts, self.steps, self.temps, self.writes = [], 0, 0, writes
        self.marks = {}                 # key -> [(formula, value)], None: no test of this transition can tell
        self.old = {}                   # key -> value or global before the region's first assignment
        self.looping, self.held = False, {}     # passes(): the tests made -> the global with the result, until a write
        self.rolls = {}                 # a COMPARE's roll -> {case value: its path}
        self.world = False              # call_if: a script runs the body too, what is no assignment is left to it
        self.lost, self.early, self.definite = set(), set(), set()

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
            return self.computed(e, path, str(ex))
        if f[0] == 'const':
            return bool(f[1])
        try:
            truth(f, f'{TMP}A')
        except _No as ex:                                      # a trigger that asks more than variables
            return self.computed(e, path, str(ex))
        try:
            g = C.simplify(C.formula(e, self.then, self.chunk))
            text = C.formula_text(g)
            if any(f'"{n}"' in text for n in self.pending) or 'DSCOND' in text:
                g = None
        except (C.Untranslatable, C.NeedsCut):
            g = None
        return self.under(path, f, g)

    instant = False                 # nothing slower than an assignment waits before this code (region, call_if)

    def computed(self, e, path, why):
        """The condition `e` below `path` when it asks for more than variables (an item somebody carries, DS2 GPL
        128@0x0581; a distance): Python computes it (runtime), once more in each pass of a loop -> path. Only where all
        of it runs before the next page, and behind nothing that may still change the world."""
        from translate import runtime as R
        got = R.store(self.temp(), ('bin', (e, '!=', ('num', 0))), self.now, self.chunk, self.dlg.ctx) \
            if self.instant and C.MORE_VALUES else None
        t = f'{TMP}T{self.temps}'
        if got is None or not R.immediate(got[0]):
            raise _No(why)
        self.acts += got[0]
        if path[0]:
            self.acts.append(_two('GlobalBAndGlobal', t, path[0]))
        return t, None

    def under(self, path, f, g, once=False):
        t = self.temp()
        if self.looping and not once and path[0]:              # the same test in the next pass: read it again
            text = C.formula_text(f)
            if text not in self.held:
                self.acts += truth(f, t)
                self.held[text], t = t, self.temp()
            self.acts += [_set(t, 0), _add(t, self.held[text]), _two('GlobalBAndGlobal', t, path[0])]
        else:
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
        if name is None or name in (self.times() or ()) or any(
                f'{p}{key}' in self.now for p in ('_clock', '_srch', '_lin', '_count', '_counted', '_mark')):
            raise _No('target')
        old = self.now.get(key)
        if old is C.OPAQUE or old is C.STALE or isinstance(old, tuple) and not C.is_bits(old) or isinstance(old, str):
            raise _No('old value')
        self.writes.add(key)
        self.held = {x: t for x, t in self.held.items() if f'"{name}"' not in x}
        return name, key, old

    def times(self):
        return self.dlg.ctx.times

    def known(self, key, v):
        for env in (self.now, self.then):
            C._written(env, key)
            env.pop(f'_was{key}', None)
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
            self.old = {**self.old, key: old if isinstance(old, int) else name}
        if cases is not None:
            cases = None if val is None or path[1] is None or len(cases) >= MAX_CASES else [(path[1], val), *cases]
        self.marks[key] = cases
        for env in (self.now, self.then):
            C._written(env, key)
            env.pop(key, None); env.pop(f'_was{key}', None)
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
        if self.world:
            raise _No('counted twice')                         # the script counts it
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
        u, own = C.unwrap(val), own_bits(tgt, val)
        if own:
            return self.bits(tgt, *own, path)
        src = None if self.world else truth_source(u)
        if src is None or tgt[0] != 'var' or tgt[1] not in ('lflag', 'gflag'):
            raise _No('value')
        yes = self.test(src, path)                             # a flag, or 1 minus one: 1 where it is not 0
        if isinstance(yes, bool):
            return self.store(tgt, int(yes), path)
        no = self.other(path, yes)
        self.store(tgt, 1, yes)
        return self.store(tgt, 0, no)

    # ------------------------------------------------------------ a body that does more than assign (call_if)
    def lose(self, keys):
        """Only the script writes these: unknown to the rest of the dialog."""
        for key in keys:
            self.lost.add(key); self.marks.pop(key, None)
            for env in (self.now, self.then):
                C.forget(env, key)
                env[key] = C.OPAQUE

    def reads(self, x):
        """What the script reads in the body after the dialog wrote it: only what was written before may change."""
        if self.world:
            out = set()
            self.dlg._reads(x, self.chunk, out)
            self.early |= out - self.definite

    def attempt(self, chunk, addr, end, run):
        """run() one statement that ends at `end`; in a world body its writes are lost when it can't be computed."""
        if not self.world:
            return run()
        keep = [dict(x) for x in (self.now, self.then, self.marks, self.old)]
        sets = [set(x) for x in (self.writes, self.early, self.definite)]
        n, chunk0 = len(self.acts), self.chunk
        try:
            return run()
        except _No:
            self.now, self.then, self.marks, self.old = keep
            self.writes, self.early, self.definite = sets
            self.chunk = chunk0
            del self.acts[n:]
            written, _, reads = self.dlg.silent_body(chunk, addr, end, end)
            if written is None:
                raise
            self.early |= reads - self.definite
            self.lose(written)

    def fork(self, chunk, acc, nxt, raw, other, end, path, depth):
        self.reads(acc)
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
            if self.world and n in ('WHILE', 'COMPARE'):
                raise _No(n)                                   # the script rolls its own dice
            if n == 'WHILE':
                go = self.test(acc, path)
                if not isinstance(go, bool):
                    out = ch.false_target(ins)
                    self.passes(ch, chunk, k, acc, nxt, out, go, path, depth)
                    addr = out; continue
                addr = nxt if go else ch.false_target(ins); continue
            if n in ('WEND', 'JUMP'):
                addr = gplir.addr_of(ins.args[0]); continue
            if n == 'IF':
                raw = gplir.addr_of(ins.args[0])
                j = ch.index(raw)
                end, other = raw, None
                if j is not None and ch.ins[j].name == 'ELSE':
                    end, other = gplir.addr_of(ch.ins[j].args[0]), raw + ch.ins[j].size
                self.attempt(chunk, addr, end, lambda: self.fork(chunk, acc, nxt, raw, other, end, path, depth))
                addr = end; continue
            if n == 'COMPARE':
                cmp.append(self.compare(ins.args[0], path)); addr = nxt; continue
            if n in ('IFCOMPARE', 'ORELSE') and cmp:
                end = gplir.addr_of(ins.args[1] if n == 'IFCOMPARE' else ins.args[0])
                e, rest, done = cmp[-1]
                if done:
                    addr = end; continue
                if n == 'ORELSE':
                    for yes in self.rolls.get(e, {}).values() if isinstance(e, str) else ():
                        rest = self.other(rest, yes)
                    self.block(chunk, nxt, end, rest, depth + 1)
                    addr = end; continue
                yes = self.case(e, ins.args[0], rest)
                if yes is True:
                    cmp[-1] = (e, rest, True)
                    self.block(chunk, nxt, end, rest, depth + 1)
                elif yes is not False:
                    if not isinstance(e, str):                 # a roll is one value: its cases exclude each other
                        cmp[-1] = (e, self.other(rest, yes), False)
                    self.block(chunk, nxt, end, yes, depth + 1)
                addr = end; continue
            if n == 'CMPEND' and cmp:
                cmp.pop(); addr = nxt; continue
            if n == 'CALL_LOCAL':
                self.block(chunk, gplir.addr_of(ins.args[0]), None, path, depth + 1); addr = nxt; continue
            if n in ('LOCAL_RET', 'END_FUNCTION') and stop is None:
                return
            if n in ('SET', *INCS):
                self.reads(ins.args[1:] if n != 'SET' or own_bits(*ins.args) is None else ())
                self.attempt(chunk, addr, nxt, lambda: self.assign(*ins.args, path) if n == 'SET' else
                             self.step(ins.args[0], INCS[n], path))
                if self.world and path == self.root and ins.args[0][0] == 'var':
                    self.definite.add(C.var_key(ins.args[0], self.chunk))
                addr = nxt; continue
            if self.world and n not in ('IFCOMPARE', 'ORELSE', 'CMPEND'):
                self.attempt(chunk, addr, nxt, lambda: self.leave(n)); addr = nxt; continue
            raise _No(n)

    def passes(self, ch, chunk, k, acc, nxt, out, go, path, depth):
        """`WHILE v < c` for a counter whose start is known only in the game (DS2 GPL 109@0x067a: the replies already
        on offer, a sum of flags; five random topics fill it up): v is never negative and each pass ends with v += 1, so
        c passes are enough, each under the test before it."""
        n = counted(ch, k, acc, nxt, out)
        if n is None:
            raise _No('loop')
        back = ch.ins[ch.index(out) - 1].addr
        self.looping = True
        for i in range(n):
            if i:
                go = self.test(acc, path)
                if go is False:
                    return
                if go is True:
                    go = path
            self.block(chunk, nxt, back, go, depth + 1)
            path = go                                          # v only grows: a pass runs only if the one before did

    root = None                     # call_if: the path of its test

    def leave(self, n):
        raise _No(n)                                           # the script's: `attempt` looks what it writes

    def compare(self, e, path):
        """COMPARE(e): (expression, or the global its roll went to; path of the cases left; one taken for sure)."""
        n = C._rand(C.unwrap(e))
        if n:
            t = self.temp()                                    # a roll of its own (the Plus form: core->Roll); without
            self.acts.append(f'SetGlobalRandom("{t}","GLOBAL",1,{n},-1)')         # it all read one roll per pass
            self.rolls[t] = {}
            return t, path, False
        return e, path, False

    def case(self, e, val, path):
        if isinstance(e, str):
            c = C.static(val, self.now, self.chunk)
            if not isinstance(c, int):
                raise _No('case')
            if c in self.rolls[e]:
                return False                                   # the case before took it
            yes = self.rolls[e][c] = self.under(path, ('lit', f'Global("{e}","GLOBAL",{c})'), None, once=True)
            return yes
        return self.test(('bin', (e, '==', val)), path)


def _never_negative(e):
    e = C.unwrap(e)
    if e[0] == 'num':
        return e[1] >= 0
    if e[0] == 'var':
        return e[1] in ('lflag', 'gflag')
    return e[0] == 'bin' and all(op in ('+', '==', '!=', '<', '>', '<=', '>=', '&&', '||') for op in e[1][1::2]) and         all(_never_negative(x) for x in e[1][::2])


def counted(ch, k, acc, nxt, out):
    """The WHILE at k with the test `v < c`, v a local number that is never negative, and `v += 1` as the last statement
    of its body -> c, the most passes it can make; else None."""
    e = C.unwrap(acc)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] != '<':
        return None
    v, c = C.unwrap(e[1][0]), C.unwrap(e[1][2])
    j = ch.index(out)
    if v[:2] != ('var', 'lnum') or c[0] != 'num' or not 0 < c[1] <= MAX_PASSES or j is None or j < 2:
        return None
    wend, inc = ch.ins[j - 1], ch.ins[j - 2]
    if wend.name != 'WEND' or INCS.get(inc.name) != 1 or C.unwrap(inc.args[0]) != v:
        return None
    for x in ch.ins:                    # every write of v in its chunk, not only the loop's
        if x.args and isinstance(x.args[0], tuple) and x.args[0] == v and not (
                INCS.get(x.name) == 1 or x.name in ('SET', 'BYTE+=', 'WORD+=', 'LONG+=') and _never_negative(x.args[1])
                or x.name in ('COMPARE', 'ACCUM', 'PRINT_NUMBER')):
            return None
    return c[1]


def own_bits(tgt, val):
    """`v = v | k`, `v = v &~ k` with a constant k -> (op, k), else None. Done twice, it is done once: a script may
    repeat it (call_if)."""
    u = C.unwrap(val)
    if u[0] == 'bin' and len(u[1]) == 3 and u[1][1] in ('|', '&~') and C.unwrap(u[1][0]) == tgt:
        k = C.unwrap(u[1][2])
        if k[0] == 'num' and isinstance(k[1], int) and k[1] >= 0:
            return u[1][1], k[1]
    return None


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


def _instant(actions):
    from translate import runtime as R
    return R.immediate(actions or [])


def region(dlg, chunk, start, stop, env, actions):
    """The text-free code from `start` to `stop` -> the actions that do it (env: what is known after it), or None."""
    pending = {m for a in actions for m in _NAME.findall(a) if m != 'GLOBAL'} if actions else set()
    r = _Region(dlg, chunk, stop, env, pending, set())
    r.instant = _instant(actions)
    try:
        r.block(chunk, start, stop, (None, None))
    except _No:
        return None
    if not r.acts and not r.marks:
        return []
    return _finish(r, env, actions)


def call_if(dlg, chunk, k, tgt, env, actions, written, reads):
    """The IF at instruction k, up to `tgt` (no ELSE), whose text-free body assigns variables and also does something in
    the world (creatures removed, DS2 GPL 137@0x0ee5; money): the dialog computes the test and what the body assigns, and
    a script runs the body when the test held (DialogBuilder.call_script, which leaves the test to the script too and
    knows nothing of the variables afterwards). -> actions, or None.

    The script runs the assignments again, later: only constants and set or cleared bits are computed here, and nothing
    the body tests before it writes it."""
    ch = dlg.chunk(chunk)
    nxt = ch.ins[k].addr + ch.ins[k].size
    pending = {m for a in actions for m in _NAME.findall(a) if m != 'GLOBAL'} if actions else set()
    r = _Region(dlg, chunk, tgt, env, pending, set())
    r.instant = _instant(actions)
    try:
        yes = r.test(env.get('accum', ('num', 0)), (None, None))
        if isinstance(yes, bool):
            return None
        r.world, r.root = True, yes
        r.then['accum'] = ('num', 0)
        r.block(chunk, nxt, tgt, yes, 1)
    except _No:
        return None
    if r.early & (r.writes - r.lost):
        return None
    if r.lost & r.writes:                                      # computed first, lost later: the script has the last word
        r.writes -= r.lost
    call, scratch = [], dict(env)
    dlg.call_script(chunk, ch.index(nxt), tgt, scratch, call, written, reads)
    m = re.fullmatch(r'SetGlobal\("(\w+)","(\w+)",1\)', call[-1])
    acts = _finish(r, env, actions)
    return acts + call[:-1] + [f'GlobalBOrGlobal("{m[1]}","{m[2]}","{yes[0]}","GLOBAL")']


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
