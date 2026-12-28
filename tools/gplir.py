"""GPL bytecode -> structured IR (instructions with expression trees), for the GPL->BCS/DLG translator.

Grammar follows vendor/gpl_parser.py (yuan-ti, MIT) / OpenDS gpl-bytecode.md; this module returns
objects instead of text.

Expressions (tuples, hashable):
  ('num', v)                 literal
  ('accum',)                 the accumulator
  ('var', kind, idx)         kind in lstr lnum lbignum gstr gnum gname gbignum gflag lflag (gname idx = slot - 0x20)
  ('name', id)               object id (NAME(-id))
  ('str', text)              inline string ('<name>' for INTRODUCE)
  ('field', objexpr, path)   object field reference; objexpr = ('obj', id) | ('special', n)
  ('call', Instr)            embedded command; value = accum after it (RETVAL)
  ('bin', (e0, op1, e1, ...))  left-to-right, no precedence; ops are '+','==','&&',...
Instructions: Instr(addr, op, name, args, extra)
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from vendor import gpl_parser as V
import gpl


class Instr:
    __slots__ = ('addr', 'op', 'name', 'args', 'extra', 'size')

    def __init__(self, addr, op, name, args, extra=None):
        self.addr, self.op, self.name, self.args, self.extra = addr, op, name, args, extra
        self.size = 0

    def __repr__(self):
        return f'{self.addr:05x} {self.name}{tuple(self.args)}' + (f' {self.extra}' if self.extra else '')


class GplError(Exception):
    pass


SCRATCH_FIELDS = (7, 25, 33)      # DS2 fields the scripts keep their own bits in (translate.core.F_DS2_SCRATCH)


class FieldRead(tuple):
    """The field node of a REQUEST 48; equal to the plain node (core._clobber_walk tells them apart)."""
    __slots__ = ()


# Field 3 (an item's value) is a scratch field only through REQUEST 48/49: GPL 30 parks an NPC's field 33 in the sleeping
# figure's (6081). A direct `obj.3` stays the item's price, so the request's field has a number of its own.
REQUEST_FIELD3 = 1003


def scratch_read(ins):
    """DS2's REQUEST(48, who, f, 0) inside an expression (GET_FIELD of the one object `who`: ovr35+0x2327, no
    register is written; DS1 has no code 48) for a scratch field -> the same ('field', who, (f,)) node a direct
    `obj_special(n).f` decodes to, else None."""
    if ins.name != 'REQUEST' or len(ins.args) < 3 or ins.args[0] != ('num', 48):
        return None
    who, f = ins.args[1], ins.args[2]
    if f == ('num', 3):
        f = ('num', REQUEST_FIELD3)
    elif f[0] != 'num' or f[1] not in SCRATCH_FIELDS:
        return None
    if who[0] == 'var' and who[1] == 'gname':
        return FieldRead(('field', ('special', 0x20 + who[2]), (f[1],)))
    return FieldRead(('field', ('obj', who[1]), (f[1],))) if who[0] == 'name' else None


class Decoder:
    def __init__(self, data: bytes, field_types: bytes = b''):
        self.d, self.pos, self.ft = data, 0, field_types

    def byte(self):
        if self.pos >= len(self.d):
            raise GplError(f'read past end at {self.pos:#x}')
        b = self.d[self.pos]; self.pos += 1
        return b

    def word(self):
        return (self.byte() << 8) | self.byte()

    def sword(self):
        v = self.word()
        return v - 0x10000 if v >= 0x8000 else v

    def peek(self):
        return self.d[self.pos] if self.pos < len(self.d) else None

    # ---- operands
    def string(self):
        k = self.peek()
        if k == V.STR_INTRODUCE:
            self.pos += 1; return ('str', '<name>')
        if k == V.STR_COMPRESSED:
            self.pos += 1
            acc, shift, out = 0, 1, []
            while len(out) < V.STR_MAX:
                if shift > 0:
                    acc = ((acc << 8) & 0xFF00) | self.byte()
                c = (acc >> shift) & 0x7F
                if c == V.STR_END_CHAR:
                    break
                out.append(chr(c) if 0x20 <= c <= 0x7E else ' ')
                shift = shift + 1 if shift < 7 else 0
            return ('str', ''.join(out))
        if k == V.STR_RAW:
            self.pos += 1
            out = []
            while len(out) < V.STR_MAX:
                c = (self.byte() << 2) & 0xFF
                if c == V.STR_END_CHAR:
                    break
                out.append(chr(c) if 0x20 <= c <= 0x7E else ' ')
            return ('str', ''.join(out))
        return ('str', '<last>')

    def variable(self, b):
        wide = b >= 0xC0
        vt = (b - 0x40 if wide else b) & 0x7F
        idx = self.word() if wide else self.byte()
        name = V._VAR_TYPE_NAMES.get(vt)
        if name is None:
            raise GplError(f'bad variable type {b:#04x}')
        if vt == 0x09:
            idx -= V.GNAME_BASE
        return ('var', name, idx)

    def complex_ref(self):
        oid = self.word()
        path = tuple(self.byte() for _ in range(self.byte()))
        obj = ('special', oid & 0x7FFF) if oid >= 0x8000 else ('obj', oid)
        return ('field', obj, path)

    def operand(self):
        b = self.byte()
        if b < 0x80:
            v = (b << 8) | self.byte()
            return ('num', v - 0x10000 if v >= 0x8000 else v)
        if b == V.EXPR_ACCUM:
            return ('accum',)
        if b == V.EXPR_BIGNUM:
            v = (self.word() << 16) | self.word()
            return ('num', v - (1 << 32) if v >= 1 << 31 else v)
        if b == V.EXPR_RETVAL:
            ins = self.instruction(self.byte(), self.pos - 1)
            return scratch_read(ins) or ('call', ins)
        if b == V.EXPR_BYTE:
            v = self.byte(); return ('num', v - 0x100 if v >= 0x80 else v)
        if b == V.EXPR_WORD:
            return ('num', self.sword())
        if b == V.EXPR_NAME:
            return ('name', self.word())
        if b == V.EXPR_STRING:
            return self.string()
        if b == V.EXPR_COMPLEX:
            return self.complex_ref()
        if 0x81 <= b <= 0x8E or 0xC1 <= b <= 0xCE:
            return self.variable(b)
        raise GplError(f'bad operand byte {b:#04x}')

    def expr(self):
        """Returns a single operand or ('bin', (...)); parentheses become nested 'bin'."""
        stack = [[]]
        while True:
            if self.peek() == V.EXPR_OPEN:
                self.pos += 1
                stack.append([])
                if len(stack) > V.MAX_PAREN:
                    raise GplError('parens too deep')
                continue
            stack[-1].append(self.operand())
            while len(stack) > 1 and self.peek() == V.EXPR_CLOSE:
                self.pos += 1
                inner = stack.pop()
                stack[-1].append(inner[0] if len(inner) == 1 else ('bin', tuple(inner)))
            nxt = self.peek()
            if nxt in V._OP_SYMBOLS:
                self.pos += 1
                stack[-1].append(V._OP_SYMBOLS[nxt])
                continue
            while len(stack) > 1:          # unclosed parens: fold
                inner = stack.pop()
                stack[-1].append(inner[0] if len(inner) == 1 else ('bin', tuple(inner)))
            top = stack[0]
            return top[0] if len(top) == 1 else ('bin', tuple(top))

    def target(self):
        b = self.byte() & 0x7F
        wide = bool(b & 0x40)
        vt = (b + 0xC0) & 0xFF if wide else b
        if vt >= 0x10:
            return self.complex_ref()
        idx = self.word() if wide else self.byte()
        name = V._VAR_TYPE_NAMES.get(vt)
        if name is None:
            raise GplError(f'bad assignment type {b:#04x}')
        return ('var', name, idx)

    # ---- instructions
    def instruction(self, op, addr):
        if op == 0x48:
            return self.menu(addr)
        if op == 0x16:
            val = self.expr()
            return Instr(addr, op, 'SET', [self.target(), val])
        if op == 0x18:
            return Instr(addr, op, 'ACCUM', [self.expr()])
        if op == 0x33:
            who = self.expr()
            lo, hi = self.byte(), self.byte()
            crit = []
            while True:
                if self.peek() == V.SEARCH_QUAL:
                    self.pos += 1
                field, mode = self.byte(), self.byte()
                ft = self.ft[field] if field < len(self.ft) else 0
                crit.append((field, mode, self.expr() if 4 <= mode <= 6 and ft in V.SEARCH_EXPR_TYPES else None))
                if self.peek() != V.SEARCH_QUAL:
                    break
            return Instr(addr, op, 'SEARCH', [who], {'range': (lo, hi), 'crit': crit})
        if op == 0x40:
            if self.d[self.pos:self.pos + 2] == b'\x80\x00':
                return Instr(addr, op, 'SETRECORD', [])
            ref = self.complex_ref()
            return Instr(addr, op, 'SETRECORD', [ref, self.expr()])
        if op not in V._OPCODE_TABLE:
            raise GplError(f'invalid opcode {op:#04x}')
        mn, spec = V._OPCODE_TABLE[op]
        args = []
        for k in spec:
            if k == 'S':
                args.append(self.string())
            else:
                args.append(self.expr())       # 'A' addresses are plain literal exprs
        return Instr(addr, op, mn.replace(' ', ''), args)

    def menu(self, addr):
        pre = []
        while self.peek() in V.MENU_TEXT_OPS:
            a = self.pos; pre.append(self.instruction(self.byte(), a))
        title = self.expr()
        entries = []
        while self.peek() != V.MENU_END and len(entries) < V.MENU_MAX_ITEMS:
            while self.peek() in V.MENU_TEXT_OPS:
                a = self.pos; pre.append(self.instruction(self.byte(), a))
            text, func, cond = self.expr(), self.expr(), self.expr()
            entries.append((text, func, cond))
            while self.peek() in V.MENU_TEXT_OPS:
                a = self.pos; pre.append(self.instruction(self.byte(), a))
        if self.byte() != V.MENU_END:
            raise GplError('MENU not terminated')
        return Instr(addr, 0x48, 'MENU', [title], {'entries': entries, 'pre': pre})


def decode(data: bytes, field_types: bytes = b''):
    """Linear decode of a whole chunk -> list[Instr]; stops at the first invalid opcode."""
    dec = Decoder(bytes(data), field_types)
    out = []
    while dec.pos < len(dec.d):
        a = dec.pos
        try:
            ins = dec.instruction(dec.byte(), a)
        except GplError:
            break
        ins.size = dec.pos - a
        out.append(ins)
    return out


def addr_of(e):
    """Jump/call target expression -> int (they are literal words)."""
    return e[1] if e[0] == 'num' else None


def _replaced(x, old, new):
    """Expression, argument list or call `x` with the sub-expression `old` replaced by `new`."""
    if x == old:
        return new
    if isinstance(x, Instr):
        args = _replaced(x.args, old, new)
        if args == x.args:
            return x
        out = Instr(x.addr, x.op, x.name, args, x.extra)
        out.size = x.size
        return out
    if isinstance(x, (list, tuple)):
        out = [_replaced(y, old, new) for y in x]
        return x if all(a is b for a, b in zip(out, x)) else type(x)(out)
    return x


class Chunk:
    """A decoded GPL/MAS chunk with address index."""

    def __init__(self, gpldata, tag, num, field_types=b''):
        self.tag, self.num = tag, num
        self.ins = decode(gpl.chunk(gpldata, tag, num), field_types)
        for after, copy, at in gpl.REPEATS.get((tag, num), ()):
            k, c = (next((n for n, i in enumerate(self.ins) if (i.addr, i.name) == x), None) for x in (after, copy))
            if k is not None and c is not None:
                i = self.ins[c]
                self.ins.insert(k + 1, Instr(at, i.op, i.name, i.args, i.extra))
                self.ins[k + 1].size = after[0] + self.ins[k].size - at
                self.ins[k].size = at - after[0]
        for addr, name, args, new, *cmd in gpl.REWRITES.get((tag, num), ()):
            for i in self.ins:
                if (i.addr, i.name) == (addr, name) and args in (None, i.args):
                    i.args = new(i.args, Instr) if callable(new) else list(new)
                    if cmd:
                        i.op, i.name = cmd[0]
        for (addr, name, args), new in gpl.ADDED.get((tag, num), ()):
            k = next((n for n, i in enumerate(self.ins) if (i.addr, i.name) == (addr, name) and args in (None, i.args)), None)
            if k is None or self.ins[k].size <= len(new):
                continue
            first, end = addr + self.ins[k].size - len(new), addr + self.ins[k].size
            self.ins[k].size -= len(new)
            for n, (op, nm, ar) in enumerate(new):
                ar = ar(Instr) if callable(ar) else ar
                i = Instr(first + n, op, nm, [('num', first + a[1]) if a[0] == 'here' else a for a in ar])
                i.size = 1
                self.ins.insert(k + 1 + n, i)
            assert self.ins[k + len(new)].addr + 1 == end
        self.at = {i.addr: k for k, i in enumerate(self.ins)}
        for at, name, old, new in gpl.OBJECTS.get((tag, num), ()):
            k = self.at.get(at)
            if k is not None and self.ins[k].name == name:
                i = self.ins[k]
                args = _replaced(i.args, old, new)
                if args != i.args:
                    self.ins[k] = Instr(i.addr, i.op, i.name, args, i.extra)
                    self.ins[k].size = i.size

    def index(self, addr):
        return self.at.get(addr)

    def false_target(self, ins):
        """Where the IF or WHILE `ins` goes on when its test is false. An IF landing on an ELSE enters the else body
        (skip the ELSE). A WHILE landing on one stood at the end of the IF branch, which ran, so the ELSE jumps past
        its body: its own address is the target, and the walkers follow the jump (task while-exit-on-else)."""
        addr = addr_of(ins.args[0])
        k = self.index(addr) if ins.name == 'IF' else None
        return addr + self.ins[k].size if k is not None and self.ins[k].name == 'ELSE' else addr
