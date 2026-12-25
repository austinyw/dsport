"""A stretch of GPL code with loops, run by the game in one Python call (task ds2-rg33-init-slow).

DSUN.EXE runs a region's whole init before anything else moves. A script takes a pass of 16 ticks for every round of a loop
whose test only the game knows, and several where the round computes something: DS2's camp region 33 drew its raiders'
kind and place until an unused one came up, one draw a pass, and was ready 12 to 40 seconds after the party.

`SITES` names the stretches. Each is translated statement by statement into one DSExpr text:

    let(<variable>,<value>)     when(<test>,<statement>,...)     else(<test>,do(...),do(...))     loop(<test>,<statement>,...)
    acts(<k>,<id>)              the actions behind `#<k * 100000 + id>` (as DSExpr._case): what this statement orders object <id>
    clone(<n>,<k>,<id>,<cell>)  n creatures <id>, each with its actions, so that all copies get their orders

It starts in a pass of its own, never in the arrival's: until the party is there, nothing finds an object by its id. What a
stretch may hold is what `_Program` knows; anything else leaves the code to the walk as before.
"""
import gplir
from translate import byid
from translate import core as C
from translate import runtime as R

# (game, chunk, first address) -> the address it goes on at
SITES = {
    ('ds2', 183, 0x0034): 0x004d,       # the camp's people of an earlier visit go to storage (GPL 27@0x0001)
    ('ds2', 183, 0x0254): 0x02c3,       # those who are there turn neutral
    ('ds2', 183, 0x02dd): 0x06d9,       # one to four parties of raiders, each of another kind and at another place
}
# (game, chunk, first address) -> variables that are written, but not in what the code behind the stretch tests in the same
# pass: gnum[85] counts the raids in its bits 1, 2 and 4, from below 6, and MAS 51 goes on to test bits from 64 up
KEPT = {('ds2', 183, 0x02dd): {('gnum', 85)}}
GROUP = 100000                          # DSExpr.PC: ids are below it
SWITCH = 'DSCASE'                       # the value of the COMPARE that is open
SKIP = {'ENDIF', 'SOURCE_TRACE', 'NOP'}
QUIET = {29, 30}                        # REQUESTs that save and restore the locals: a call has its own here
STEP = {'WORD_INC': 1, 'WORD_DEC': -1}


class _No(Exception):
    """The stretch holds something this module does not know."""


class _Program:
    def __init__(self, chunk, start, end, env, ctx):
        self.chunk, self.ctx = chunk, ctx
        self.notes, self.groups, self.other = [], [], None
        code = [i for i in ctx.chunk(chunk).ins if start <= i.addr < end]
        if code and code[-1].addr + code[-1].size != end:
            raise _No('end')
        self.code = {chunk: code}
        for i in code:
            if i.name == 'CALL_GLOBAL':
                self.code[i.args[1][1]] = self.routine(i)
        self.written, self.consts = {}, {}          # variable -> its name; -> the constants it is set to
        for c, ins in self.code.items():
            for i in ins:
                if i.name in STEP or i.name in ('SET', 'WORD+='):
                    key = C.var_key(i.args[0], c)
                    self.written[key] = C.var_name(*key) if len(key) == 3 else C.var_name(key[0], key[1], c)
                    if i.name == 'SET':
                        self.consts.setdefault(key, set()).add(byid._named(i.args[1]))
        # nothing about them is known while the loops run
        self.env = {**{k: v for k, v in env.items() if not self.about(k)}, **{k: C.STALE for k in self.written}}
        self.enc = {c: R._Encoder(self.env, c, ctx) for c in self.code}
        first = self.enc[chunk]
        for e in self.enc.values():                 # one set of operands
            e.pre, e.slots, e.post, e.reads = first.pre, first.slots, first.post, first.reads

    def about(self, k):
        """Is `k` a mark of env on a variable that is written here (`_sum<key>`, `_cases<key>`, ...)?"""
        return isinstance(k, str) and any(k.endswith(repr(w)) for w in self.written)

    def routine(self, call):
        """The instructions of a called routine."""
        at, chunk = gplir.addr_of(call.args[0]), call.args[1]
        if at is None or chunk[0] != 'num':
            raise _No('call')
        code = [i for i in self.ctx.chunk(chunk[1]).ins if i.addr >= at]
        n = next((n for n, i in enumerate(code) if i.name == 'END_FUNCTION'), None)
        if n is None or any(i.name.startswith('CALL') for i in code[:n]):
            raise _No('call')
        return code[:n]

    def ids(self, var, chunk):
        """The objects that the number in `var` can name."""
        key = C.var_key(var, chunk)
        got = self.consts.get(key, set())
        if not got or not all(isinstance(v, int) for v in got):
            raise _No('object')
        if any(i.name in STEP and C.var_key(i.args[0], c) == key for c, ins in self.code.items() for i in ins):
            for c, ins in self.code.items():        # it counts: up to the constant it is compared with
                for i in ins:
                    e = C.unwrap(i.args[0]) if i.name == 'ACCUM' else ('',)
                    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '>' and C.var_key(C.unwrap(e[1][0]), c) == key:
                        last = self.consts.get(C.var_key(C.unwrap(e[1][2]), c), set())
                        if len(got) == len(last) == 1:
                            got = set(range(min(got), max(last) + 1))
                            return sorted(o for o in got if self.ctx.placed_actor(o) or self.ctx.is_made(o))
            raise _No('counter')
        return sorted(got)

    def object(self, e, chunk):
        """(expression text of the id, the ids it can be) of an object that a statement names."""
        e = C.unwrap(e)
        if e[0] == 'field' and e[1] == ('special', 0x20 + C.REG_OTHER) and C.fpath(e) == C.F_ID:
            if self.other is None:
                raise _No('gname[8]')
            return self.other
        if e[0] == 'call' and e[1].name == 'NUMTONAME' and C.unwrap(e[1].args[0])[0] == 'var':
            var = C.unwrap(e[1].args[0])
            return self.enc[chunk](var), self.ids(var, chunk)
        raise _No('object')

    def value(self, e, chunk):
        text = self.enc[chunk](e)
        for c in byid._calls(e):
            if c.name in C.REG_SETTING_CALLS:
                try:
                    self.other = self.object(c.args[C.REG_SETTING_CALLS[c.name]], chunk)
                except _No:
                    self.other = None
        return text

    def orders(self, ins, chunk, n):
        """What a statement orders its object (argument n): (its id's text, {id: actions})."""
        from translate import actions as A
        who, ids = self.object(ins.args[n], chunk)
        out = {}
        for oid in ids:
            args = list(ins.args); args[n] = ('name', oid)
            acts, why = A.map_action(gplir.Instr(ins.addr, ins.op, ins.name, args, ins.extra), dict(self.env), chunk, self.ctx)
            if why:
                self.notes.append((chunk, ins, why))
                return who, {}
            out[oid] = [a for a in acts if not a.startswith('//')]
        return who, out

    def group(self, orders):
        """The number of a group of orders, {id: actions}."""
        if orders not in self.groups:
            self.groups.append(orders)
        return self.groups.index(orders)

    def is_order(self, ins):
        if ins.name == 'REQUEST':
            return 1 if ins.args[0] == ('num', 18) else None
        return {'HUNT': 0, **{h: 2 for h in byid.HANDLERS}}.get(ins.name)

    def block(self, ins, chunk):
        """The statements of a run of instructions, as text."""
        out, k = [], 0
        made = None                                 # the CLONE whose orders are still coming: [its text, {id: actions}]

        def close():
            nonlocal made
            if made:
                n, oid, at, orders = made
                out.append(f'clone({n},{self.group(orders)},{oid},{at})')
            made = None

        def upto(addr):
            return next((j for j in range(k + 1, len(ins)) if ins[j].addr >= addr), len(ins))
        while k < len(ins):
            i = ins[k]; n = i.name
            if n in SKIP or n == 'REQUEST' and i.args[0][0] == 'num' and i.args[0][1] in QUIET:
                k += 1; continue
            if n == 'CALL_GLOBAL':
                c = i.args[1][1]                    # its code stands in for the call
                body = self.code[c]
                if all(self.is_order(x) is not None for x in body):
                    for x in body:
                        self.give(x, c, made, out)
                else:
                    close(); out += self.block(body, c)
                k += 1; continue
            if self.is_order(i) is not None:
                self.give(i, chunk, made, out)
                k += 1; continue
            close()
            if n == 'ACCUM':
                test, head = self.value(i.args[0], chunk), ins[k + 1]
                k += 1
                end = upto(gplir.addr_of(head.args[0]))
                if head.name == 'WHILE':
                    if ins[end - 1].name != 'WEND' or gplir.addr_of(ins[end - 1].args[0]) != i.addr:
                        raise _No('WHILE')
                    self.other = None
                    out.append(f'loop({",".join([test, *self.block(ins[k + 1:end - 1], chunk)])})')
                    self.other = None
                    k = end; continue
                if head.name != 'IF':
                    raise _No(head.name)
                before = self.other
                if end < len(ins) and ins[end].name == 'ELSE':
                    last = next((j for j in range(end + 1, len(ins)) if ins[j].addr >= gplir.addr_of(ins[end].args[0])), len(ins))
                    yes = self.block(ins[k + 1:end], chunk); self.other = before
                    no = self.block(ins[end + 1:last], chunk)
                    out.append(f'if({test},do({",".join(yes) or 0}),do({",".join(no) or 0}))')
                    end = last
                else:
                    body = self.block(ins[k + 1:end], chunk)
                    if body:
                        out.append(f'when({",".join([test, *body])})')
                self.other = None if self.other != before else before
                k = end; continue
            if n == 'COMPARE':
                out.append(f'let({SWITCH},{self.value(i.args[0], chunk)})')
            elif n == 'IFCOMPARE':
                end = upto(gplir.addr_of(i.args[1]))
                body = self.block(ins[k + 1:end], chunk)
                if body:
                    out.append(f'when({",".join([f"eq(g({SWITCH}),{self.value(i.args[0], chunk)})", *body])})')
                k = end; continue
            elif n == 'CMPEND':
                pass
            elif n in ('SET', 'WORD+=', *STEP):
                name = self.written[C.var_key(i.args[0], chunk)]
                if n == 'SET':
                    v = self.value(i.args[1], chunk)
                else:
                    v = f'add(g({name}),{STEP[n] if n in STEP else self.value(i.args[1], chunk)})'
                out.append(f'let({name},{v})')
            elif n == 'CLONE':
                who, ids = self.object(i.args[0], chunk)
                enc = self.enc[chunk]
                at = f'{enc(i.args[2])},{enc(i.args[3])},{enc.corners(self.ctx.region)}'
                made = [enc(i.args[1]), who, at, {o: [] for o in ids}]
                self.other = who, ids
            elif n == 'TELEPORT' and C.static(i.args[1], self.env, chunk) == 255:
                who, ids = self.object(i.args[0], chunk)
                out.append(f'gone({",".join([who, *(str(o) for o in ids if o in self.ctx.returning)])})')
            else:
                raise _No(n)
            k += 1
        close()
        return out

    def give(self, ins, chunk, made, out):
        """An order: to the creature just made, or to the object the statement names."""
        who, orders = self.orders(ins, chunk, self.is_order(ins))
        if not orders:
            return
        if made and who == made[1]:
            for oid, acts in orders.items():
                made[3][oid] += acts
        else:
            if made:
                raise _No('an order to another object')
            out.append(f'acts({self.group(orders)},{who})')

    def text(self):
        body = self.block(self.code[self.chunk], self.chunk)
        own = sorted({n for k, n in self.written.items() if k[0] in ('lnum', 'lflag', 'lbignum')})
        lines = [f'do({",".join([f"let({n},0)" for n in own] + body)})']       # a call's locals start at 0
        for k, group in enumerate(self.groups):
            for oid, acts in group.items():
                lines += [f'#{k * GROUP + oid}', *acts]
        return '|'.join(lines)


def starts(key, addr, ctx):
    return key[0] == 'GPL ' and (ctx.game, key[1], addr) in SITES


def translate(key, addr, env, ctx):
    """The stretch that starts at `addr` of chunk `key` -> (actions, notes [(chunk, instruction, why)], the address behind
    it), or None. `env` then knows nothing of what the stretch writes."""
    end = SITES[ctx.game, key[1], addr]
    try:
        prog = _Program(key[1], addr, end, env, ctx)
        text = prog.text()
    except (_No, R._No):
        return None
    kept = KEPT.get((ctx.game, key[1], addr), ())
    env.update({k: C.STALE for k in prog.written if k not in kept})
    for k in [k for k in env if prog.about(k)]:
        del env[k]
    C.set_register(env, C.REG_OTHER, None)
    return R._call(prog.enc[key[1]], text, ctx), prog.notes, end
