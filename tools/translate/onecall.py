"""A stretch of GPL code with loops, run by the game in one Python call (task ds2-rg33-init-slow).

DSUN.EXE runs a region's whole init before anything else moves. A script takes a pass of 16 ticks for every round of a loop
whose test only the game knows, and several where the round computes something: DS2's camp region 33 drew its raiders'
kind and place until an unused one came up, one draw a pass, and was ready 12 to 40 seconds after the party.

`SITES` names the stretches. Each is translated statement by statement into one DSExpr text:

    let(<variable>,<value>)     when(<test>,<statement>,...)     else(<test>,do(...),do(...))     loop(<test>,<statement>,...)
    acts(<k>,<id>)              the actions behind `#<k * 100000 + id>` (as DSExpr._case): what this statement orders object <id>
    clone(<n>,<k>,<id>,<cell>)  n creatures <id>, each with its actions, so that all copies get their orders
    lay(<k>,<item>,<id>,..)     a new item for object <id>: into a creature's pack, on the ground where anything else is

It starts in a pass of its own, never in the arrival's: until the party is there, nothing finds an object by its id. What a
stretch may hold is what `_Program` knows; anything else leaves the code to the walk as before.

`compute` is the same for a loop or IF of a dialog that only finds something out (`_Sum`): it writes nothing but variables.
A script could run it only when the talk is over, too late for the menu that asks the variable (GPL 54@0x0ac4, which of
twenty jann are near and free; dlgbuild.call_script). It may walk what someone carries:

    things(<who>,<statement>,...)   once for each thing; thing(0) is its id, thing(3) its value, thing(10) worn (1) or not
"""
import gplir
from translate import byid
from translate import core as C
from translate import loops
from translate import runtime as R

# (game, chunk, first address) -> the address it goes on at
SITES = {
    ('ds2', 174, 0x0110): 0x0182,       # which of the slavers 204 to 213 is nearest, for what the guards 164 to 173 say
    ('ds2', 183, 0x0034): 0x004d,      # the camp's people of an earlier visit go to storage (GPL 27@0x0001)
    ('ds2', 183, 0x0254): 0x02c3,       # those who are there turn neutral
    ('ds2', 183, 0x02dd): 0x06d9,       # one to four parties of raiders, each of another kind and at another place
    ('ds2', 324, 0x0359): 0x03e6,       # the four to eight things in a grave, a drain or a sarcophagus, for gname[12]
}
# The spectre that rises from a robbed grave (GPL 324@0x0336): of the objects the loot can go to the one creature that no
# region places. Every other receiver without a mind is scenery: what it gets lies on it
RISEN = 418
# (game, chunk, first address) -> variables that are written, but not in what the code behind the stretch tests in the same
# pass: gnum[85] counts the raids in its bits 1, 2 and 4, from below 6, and MAS 51 goes on to test bits from 64 up
KEPT = {('ds2', 183, 0x02dd): {('gnum', 85)}}
# Stretches that write nothing the code behind any of their calls reads (GPL 16@0x062e, 185@0x0272, 324@0x0287 and 0x0355):
# a dialog can order them behind other orders and go on, without a page of its own (dlgbuild.one_call)
UNREAD = {('ds2', 324, 0x0359)}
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
        self.notes, self.groups, self.other, self.set_other = [], [], None, False
        code = [i for i in ctx.chunk(chunk).ins if start <= i.addr < end]
        if code and code[-1].addr + code[-1].size != end:
            raise _No('end')
        self.code = {chunk: code}
        for i in code:
            if i.name == 'CALL_GLOBAL':
                self.code[i.args[1][1]] = self.routine(i)
        self.local = {}                             # address -> the instructions of a routine of this chunk
        todo = list(code)
        while todo:
            i = todo.pop()
            if i.name == 'CALL_LOCAL' and (at := gplir.addr_of(i.args[0])) not in self.local:
                self.local[at] = self.routine_at(chunk, at, 'LOCAL_RET')
                todo += self.local[at]
        self.all = {**self.code, chunk: code + [i for r in self.local.values() for i in r]}
        self.written, self.consts = {}, {}          # variable -> its name; -> the constants it is set to
        for c, ins in self.all.items():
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
        code = self.routine_at(chunk[1], at, 'END_FUNCTION')
        if any(i.name.startswith('CALL') for i in code):
            raise _No('call')
        return code

    def routine_at(self, chunk, at, end):
        code = [i for i in self.ctx.chunk(chunk).ins if i.addr >= at]
        n = next((n for n, i in enumerate(code) if i.name == end), None)
        if n is None:
            raise _No('call')
        return code[:n]

    def ids(self, var, chunk):
        """The objects that the number in `var` can name."""
        key = C.var_key(var, chunk)
        got = self.consts.get(key, set())
        if not got or not all(isinstance(v, int) for v in got):
            raise _No('object')
        if any(i.name in STEP and C.var_key(i.args[0], c) == key for c, ins in self.all.items() for i in ins):
            for c, ins in self.all.items():         # it counts: up to the constant it is compared with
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
        if e[:3] == ('var', 'gname', C.REG_OTHER) or \
                e[0] == 'field' and e[1] == ('special', 0x20 + C.REG_OTHER) and C.fpath(e) == C.F_ID:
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

    def lay(self, ins, chunk):
        """GIVE of one new item to gname[12]: into a creature's pack, onto anything else (fields.lay_on_scenery)."""
        n, item, to, frm = ins.args[:4]
        if C.unwrap(to)[:3] != ('var', 'gname', C.REG_OTHER1) or n != ('num', 1) or frm != ('num', 9999):
            raise _No('GIVE')
        what, ids = self.object(item, chunk)
        enc = self.enc[chunk]
        k = self.group({o: [f'CreateCreatureImpassableAllowOverlap("{C.roll_name(o, 1)}",[@],0)'] for o in ids})
        alive = sorted(o for o in (byid.creatures(self.ctx) or set()) | {RISEN} if o in C.MINDS)
        enc.reads.add(C.OTHER1_GLOBAL)
        return f'lay({",".join(map(str, (k, what, f"g({C.OTHER1_GLOBAL})", enc.point("Player1"), *alive)))})'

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
            if n == 'CALL_LOCAL' and chunk == self.chunk:
                out += self.block(self.local[gplir.addr_of(i.args[0])], chunk)
                k += 1; continue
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
            elif n == 'GIVE':
                out.append(self.lay(i, chunk))
            elif n == 'SET_OTHER':
                out.append(f'let({C.OTHER1_GLOBAL},{self.object(i.args[0], chunk)[0]})')
                self.set_other = True
            elif n == 'GETXY' and C.unwrap(i.args[0])[:3] == ('var', 'gname', C.REG_OTHER1):
                for key in C.GETXY_KEYS:
                    self.env.pop(key, None)
                self.env[C.CELL_OF] = C.REG_OTHER1          # gname[1|2]: the cell of the object in OTHER1_GLOBAL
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


ADDS = {'BYTE+=': 1, 'WORD+=': 1, 'LONG+=': 1, 'BYTE-=': -1, 'WORD-=': -1, 'LONG-=': -1}
TIMES = {'BYTE*=', 'WORD*=', 'LONG*='}
STEPS = {f'{w}_{d}': s for w in ('BYTE', 'WORD', 'LONG') for d, s in (('INC', 1), ('DEC', -1))}
TOUCH = 'DSZERO'                        # never written: AddGlobals(v, DSZERO) tells the pages that v has changed


class _Sum(_Program):
    """A stretch that writes variables and does nothing else."""

    def __init__(self, chunk, start, end, env, ctx):
        self.chunk, self.ctx = chunk, ctx
        self.notes, self.groups, self.other = [], [], None
        self.body = [i for i in ctx.chunk(chunk).ins if start <= i.addr < end]
        if not self.body or self.body[-1].addr + self.body[-1].size != end:
            raise _No('end')
        self.code = {}
        work, seen = [(chunk, self.body)], set()
        while work:
            c, ins = work.pop()
            self.code.setdefault(c, []).extend(ins)
            for i in ins:
                if i.name in ('CALL_LOCAL', 'CALL_GLOBAL') and (at := self.callee(i, c)) not in seen:
                    seen.add(at); work.append((at[0], self.routine_at(*at)))
        self.written, self.consts = {}, {}
        for c, ins in self.code.items():
            for i in ins:
                if i.name in STEPS or i.name in ADDS or i.name in TIMES or i.name == 'SET':
                    if i.args[0][0] != 'var':
                        raise _No('field')
                    key = C.var_key(i.args[0], c)
                    self.written[key] = C.var_name(i.args[0][1], i.args[0][2], c)
                    if self.written[key] is None or key[0] == 'gname':
                        raise _No('register')
        if any(k in C.CLOCK or n in (getattr(ctx, 'clock', None) or {}) for k, n in self.written.items()):
            raise _No('clock')
        plain = R._Encoder(env, chunk, ctx)
        for k in self.written:                      # what they hold before must be in their globals
            if env.get(k) in (C.OPAQUE, C.STALE) and not plain.held(k, env.get(k)) and not self.sets_first(k):
                raise _No('unknown before')
        self.env = {k: v for k, v in env.items() if k not in self.written and not self.about(k)}
        first = R._Encoder(self.env, chunk, ctx)
        self.enc = {c: first if c == chunk else R._Encoder(self.env, c, ctx) for c in self.code}
        for e in self.enc.values():
            e.pre, e.slots, e.post, e.reads = first.pre, first.slots, first.post, first.reads

    def sets_first(self, key):
        """Is `key` set to a value before the stretch's first test?"""
        for i in self.body:
            if i.name == 'SET' and C.var_key(i.args[0], self.chunk) == key:
                return key not in {C.var_key(v, self.chunk) for v in C._vars_in(i.args[1])}
            if i.name not in ('SET', *SKIP):
                return False
        return False

    def callee(self, call, chunk):
        c = chunk if call.name == 'CALL_LOCAL' else C.unwrap(call.args[1])[1] if C.unwrap(call.args[1])[0] == 'num' else None
        at = gplir.addr_of(call.args[0])
        if c is None or at is None:
            raise _No('call')
        return c, at

    def routine_at(self, chunk, at):
        ch = self.ctx.chunk(chunk)
        k = ch.index(at)
        n = next((n for n in range(k, len(ch.ins)) if ch.ins[n].name in ('LOCAL_RET', 'END_FUNCTION')), None) if k is not None else None
        if n is None or any(i.name == 'EXIT_GPL' for i in ch.ins[k:n]) \
                or any(gplir.addr_of(i.args[0]) > ch.ins[n].addr for i in ch.ins[k:n] if i.name in ('IF', 'WHILE', 'ELSE')):
            raise _No('call')
        return ch.ins[k:n]

    def object(self, e, chunk):
        e = C.unwrap(e)
        return self.enc[chunk].number(e), ()

    def value(self, e, chunk):
        enc = self.enc[chunk]
        text = enc(e)
        for c in byid._calls(e):
            if c.name in C.REG_SETTING_CALLS:
                self.found(C.unwrap(c.args[C.REG_SETTING_CALLS[c.name]]), chunk)
        return text

    def found(self, e, chunk):
        """gname[8] is now the object `e` (None: not known), for the tests that follow."""
        from translate import fields
        text = None
        if e is not None:
            try:
                text = fields.object_number(self.enc[chunk], e)
            except R._No:
                pass
        self.see(text)

    def see(self, text):
        """... as an expression, or loops.ME: the member that the party walk is at."""
        self.other = text
        C.set_register(self.env, C.REG_OTHER, loops.ME if text == loops.ME else None)
        self.env[R.NUMBERED + str(C.REG_OTHER)] = None if text == loops.ME else text

    def block(self, ins, chunk):
        out, k = [], 0

        def upto(addr):
            return next((j for j in range(k + 1, len(ins)) if ins[j].addr >= addr), len(ins))
        while k < len(ins):
            i = ins[k]; n = i.name
            if n in SKIP or n == 'CMPEND':
                k += 1; continue
            if n in ('CALL_LOCAL', 'CALL_GLOBAL'):
                c, at = self.callee(i, chunk)
                self.depth = getattr(self, 'depth', 0) + 1
                if self.depth > 6:
                    raise _No('call')
                out += self.block(self.routine_at(c, at), c)
                self.depth -= 1
            elif n == 'ACCUM' and k + 1 < len(ins) and ins[k + 1].name in ('IF', 'WHILE'):
                head = ins[k + 1]
                acc = C.unwrap(i.args[0])
                pack = head.name == 'WHILE' and acc[0] == 'call' and acc[1].name == 'SETTHING'
                before = self.other
                if head.name == 'WHILE':
                    self.found(None, chunk)          # it may come from the round before
                test = None if pack else self.value(i.args[0], chunk)
                k += 1
                end = upto(gplir.addr_of(head.args[0]))
                if head.name == 'WHILE':
                    if ins[end - 1].name != 'WEND' or gplir.addr_of(ins[end - 1].args[0]) != i.addr:
                        raise _No('WHILE')
                    if pack:
                        out.append(self.things(acc[1], ins[k + 1:end - 1], chunk))
                    else:
                        out.append(f'loop({",".join([test, *self.block(ins[k + 1:end - 1], chunk)])})')
                    self.found(None, chunk)
                elif end < len(ins) and ins[end].name == 'ELSE' or ins[end - 1].name == 'ELSE':
                    mid = end if end < len(ins) and ins[end].name == 'ELSE' else end - 1
                    last = next((j for j in range(mid + 1, len(ins)) if ins[j].addr >= gplir.addr_of(ins[mid].args[0])), len(ins))
                    then = self.other
                    yes = self.block(ins[k + 1:mid], chunk)
                    self.see(then)
                    no = self.block(ins[mid + 1:last], chunk)
                    out.append(f'if({test},do({",".join(yes) or 0}),do({",".join(no) or 0}))')
                    end = last
                    if self.other != then:
                        self.found(None, chunk)
                else:
                    then = self.other
                    body = self.block(ins[k + 1:end], chunk)
                    out.append(f'when({",".join([test, *body])})' if body else f'when({test},0)')
                    if self.other != then:
                        self.found(None, chunk)
                k = end; continue
            elif n == 'COMPARE':
                out.append(f'let({SWITCH},{self.value(i.args[0], chunk)})')
            elif n == 'IFCOMPARE':
                end = upto(gplir.addr_of(i.args[1]))
                body = self.block(ins[k + 1:end], chunk)
                if any(x.name == 'COMPARE' for x in ins[k + 1:end]):
                    raise _No('COMPARE in a case')
                if body:
                    out.append(f'when({",".join([f"eq(g({SWITCH}),{self.value(i.args[0], chunk)})", *body])})')
                k = end; continue
            elif n == 'SET' or n in ADDS or n in STEPS or n in TIMES:
                name = self.written[C.var_key(i.args[0], chunk)]
                walk = C.unwrap(i.args[1]) if n == 'SET' else ()
                if walk[:1] == ('call',) and walk[1].name == 'GETPARTY':
                    v = f'member({self.enc[chunk](walk[1].args[0])})'
                    self.see(loops.ME)
                elif n == 'SET':
                    v = self.value(i.args[1], chunk)
                elif n in STEPS:
                    v = f'add(g({name}),{STEPS[n]})'
                elif n in TIMES:
                    v = f'mul(g({name}),{self.value(i.args[1], chunk)})'
                else:
                    v = f'{"add" if ADDS[n] > 0 else "sub"}(g({name}),{self.value(i.args[1], chunk)})'
                out.append(f'let({name},{v})')
            else:
                raise _No(n)
            k += 1
        return out

    def things(self, call, ins, chunk):
        """WHILE SETTHING(who, n): <body>; n-- (from 9999): the counter only leads from one thing to the next."""
        from translate import fields
        who, n = call.args
        if not ins or ins[-1].name != 'WORD_DEC' or ins[-1].args[0] != n or R.IN_PACK in self.env:
            raise _No('SETTHING')
        enc = self.enc[chunk]
        enc.reads.add('@')
        sold = fields.merchant(enc, who)
        text = str(sold) if sold is not None else fields.owner_of_pack(enc, who)
        self.env[R.IN_PACK] = True
        try:
            body = self.block(ins[:-1], chunk)
        finally:
            del self.env[R.IN_PACK]
        return f'things({text},{",".join(body)})'

    def text(self):
        return f'do({",".join(self.block(self.body, self.chunk))})'


def compute(chunk, start, end, env, actions, ctx):
    """The loop or IF start..end of a dialog, worked out before the next page -> (all the transition's actions, the
    variables it writes), or None: it does something else, or asks what the game cannot be asked."""
    try:
        prog = _Sum(chunk, start, end, env, ctx)
        text = prog.text()
    except (_No, R._No, C.Untranslatable, IndexError, TypeError, KeyError):
        return None
    enc = prog.enc[chunk]
    call = R._call(enc, text, ctx) + [f'AddGlobals("{n}","{TOUCH}")' for n in sorted(set(prog.written.values()))]
    acts = R.before_page(actions, call, enc.reads | {'@'})
    return None if acts is None else (acts, set(prog.written))


def _asks_too_much(ins, env, chunk):
    """Has a walk over the party a test or value that the slot by slot walk (bafbuild.party_step) cannot express?"""
    env = {**env, f'_reg{C.REG_OTHER}': 'Player1'}
    for i in ins:
        try:
            if i.name == 'ACCUM':
                C.formula(i.args[0], dict(env), chunk)
            elif i.name == 'SET' and any(c.name != 'GETPARTY' for c in byid._calls(i.args[1])):
                return True
        except C.Untranslatable:
            return True
        except C.NeedsCut:
            pass
    return False


def party_walk(ch, k, env, chunk, ctx):
    """In a script: the walk over the party that starts at ch.ins[k] (the ACCUM of its WHILE) and only finds something out
    -> (actions, the address behind it), or None. `env` then knows nothing of what it writes."""
    if C.GAME != 'ds2' or ch.ins[k].name != 'ACCUM' or k + 1 >= len(ch.ins) or ch.ins[k + 1].name != 'WHILE':
        return None
    start, end = ch.ins[k].addr, gplir.addr_of(ch.ins[k + 1].args[0])
    body = [i for i in ch.ins[k:] if i.addr < end]
    if not any(i.name == 'SET' and C.unwrap(i.args[1])[:1] == ('call',) and C.unwrap(i.args[1])[1].name == 'GETPARTY'
               for i in body) or not _asks_too_much(body, env, chunk):
        return None
    try:
        prog = _Sum(chunk, start, end, env, ctx)
        text = prog.text()
    except (_No, R._No, C.Untranslatable, IndexError, TypeError, KeyError):
        return None
    env.update({key: C.STALE for key in prog.written})
    for key in [key for key in env if prog.about(key)]:
        del env[key]
    C.set_register(env, C.REG_OTHER, None)
    return R._call(prog.enc[chunk], text, ctx), end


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
    if prog.set_other:
        C.set_register(env, C.REG_OTHER1, None)
    return R._call(prog.enc[key[1]], text, ctx), prog.notes, end
