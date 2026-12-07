"""Tiny 16-bit x86 (real mode, with 386 0x66/0x0F forms) disassembler for reading DSUN.EXE code.

No third-party disassembler is installed; this covers the instructions Borland C emits in the Dark Sun
overlays (mov/alu/push/pop/call/jcc/les/lea/movzx/shifts/string ops). Anything else prints as `db`.

    python tools/x86dis16.py DSUN.EXE FILE_OFFSET [COUNT] [--ip IP]
    python tools/x86dis16.py --ds2-request N...   # the DS2 REQUEST dispatcher's arm for each code N

Addresses print as cs offsets (IP); far calls print `call far seg:off` with the raw segment word (in an
overlay that word is a segtab byte offset, see opends docs/reference/overlay-formats.md).
"""
import struct
import sys

R16 = ['ax', 'cx', 'dx', 'bx', 'sp', 'bp', 'si', 'di']
R32 = ['e' + r for r in R16]
R8 = ['al', 'cl', 'dl', 'bl', 'ah', 'ch', 'dh', 'bh']
SEG = ['es', 'cs', 'ss', 'ds', 'fs', 'gs', '?', '?']
EA = ['bx+si', 'bx+di', 'bp+si', 'bp+di', 'si', 'di', 'bp', 'bx']
ALU = ['add', 'or', 'adc', 'sbb', 'and', 'sub', 'xor', 'cmp']
SHF = ['rol', 'ror', 'rcl', 'rcr', 'shl', 'shr', 'sal', 'sar']
JCC = ['jo', 'jno', 'jb', 'jae', 'jz', 'jnz', 'jbe', 'ja', 'js', 'jns', 'jp', 'jnp', 'jl', 'jge', 'jle', 'jg']

# DS2 DSUN.EXE: overlay 35 (the REQUEST dispatcher at +0x165, jump table at +0x6c7, codes 1..53)
DS2_OVR35 = 0x8bdc0
DS2_REQ_TABLE, DS2_REQ_CODES = 0x6c7, 53


class Dis:
    def __init__(self, data, off, ip):
        self.d, self.p, self.ip0, self.off0 = data, off, ip, off

    def ip(self):
        return self.ip0 + self.p - self.off0

    def b(self):
        v = self.d[self.p]
        self.p += 1
        return v

    def sb(self):
        v = struct.unpack_from('<b', self.d, self.p)[0]
        self.p += 1
        return v

    def w(self):
        v = struct.unpack_from('<H', self.d, self.p)[0]
        self.p += 2
        return v

    def sw(self):
        v = struct.unpack_from('<h', self.d, self.p)[0]
        self.p += 2
        return v

    def dw(self):
        v = struct.unpack_from('<I', self.d, self.p)[0]
        self.p += 4
        return v

    def modrm(self, size, seg):
        m = self.b()
        mod, reg, rm = m >> 6, (m >> 3) & 7, m & 7
        regs = {8: R8, 16: R16, 32: R32}[size]
        if mod == 3:
            return reg, regs[rm]
        if mod == 0 and rm == 6:
            a = f'[{seg + ":" if seg else ""}{self.w():#x}]'
        else:
            disp = self.sb() if mod == 1 else self.sw() if mod == 2 else 0
            a = f'[{seg + ":" if seg else ""}{EA[rm]}{disp:+#x}]' if disp else f'[{seg + ":" if seg else ""}{EA[rm]}]'
        pre = {8: 'byte ', 16: 'word ', 32: 'dword '}[size]
        return reg, pre + a

    def one(self):
        start, seg, o32, rep = self.p, '', False, ''
        while True:
            op = self.b()
            if op in (0x26, 0x2e, 0x36, 0x3e, 0x64, 0x65):
                seg = {0x26: 'es', 0x2e: 'cs', 0x36: 'ss', 0x3e: 'ds', 0x64: 'fs', 0x65: 'gs'}[op]
            elif op == 0x66:
                o32 = True
            elif op in (0xf2, 0xf3):
                rep = 'rep '
            else:
                break
        sz = 32 if o32 else 16
        regs = R32 if o32 else R16
        imm = self.dw if o32 else self.w
        t = None
        if op < 0x40 and op & 7 < 6:
            k, f = ALU[op >> 3], op & 7
            if f == 0:
                r, a = self.modrm(8, seg); t = f'{k} {a}, {R8[r]}'
            elif f == 1:
                r, a = self.modrm(sz, seg); t = f'{k} {a}, {regs[r]}'
            elif f == 2:
                r, a = self.modrm(8, seg); t = f'{k} {R8[r]}, {a}'
            elif f == 3:
                r, a = self.modrm(sz, seg); t = f'{k} {regs[r]}, {a}'
            elif f == 4:
                t = f'{k} al, {self.b():#x}'
            else:
                t = f'{k} {regs[0]}, {imm():#x}'
        elif op in (0x06, 0x0e, 0x16, 0x1e):
            t = f'push {SEG[op >> 3]}'
        elif op in (0x07, 0x17, 0x1f):
            t = f'pop {SEG[op >> 3]}'
        elif 0x40 <= op < 0x60:
            t = f'{["inc", "dec", "push", "pop"][(op - 0x40) >> 3]} {regs[op & 7]}'
        elif op == 0x60:
            t = 'pusha'
        elif op == 0x61:
            t = 'popa'
        elif op == 0x68:
            t = f'push {imm():#x}'
        elif op == 0x6a:
            t = f'push {self.sb():#x}'
        elif op in (0x69, 0x6b):
            r, a = self.modrm(sz, seg)
            t = f'imul {regs[r]}, {a}, {(imm() if op == 0x69 else self.sb()):#x}'
        elif 0x70 <= op < 0x80:
            d = self.sb(); t = f'{JCC[op - 0x70]} {self.ip() + d:#x}'
        elif op in (0x80, 0x81, 0x83):
            r, a = self.modrm(8 if op == 0x80 else sz, seg)
            v = self.b() if op == 0x80 else imm() if op == 0x81 else self.sb()
            t = f'{ALU[r]} {a}, {v:#x}'
        elif op in (0x84, 0x85):
            r, a = self.modrm(8 if op == 0x84 else sz, seg); t = f'test {a}, {(R8 if op == 0x84 else regs)[r]}'
        elif op in (0x86, 0x87):
            r, a = self.modrm(8 if op == 0x86 else sz, seg); t = f'xchg {a}, {(R8 if op == 0x86 else regs)[r]}'
        elif 0x88 <= op <= 0x8b:
            s = 8 if op & 1 == 0 else sz
            r, a = self.modrm(s, seg)
            rr = (R8 if s == 8 else regs)[r]
            t = f'mov {a}, {rr}' if op < 0x8a else f'mov {rr}, {a}'
        elif op == 0x8c:
            r, a = self.modrm(16, seg); t = f'mov {a}, {SEG[r]}'
        elif op == 0x8e:
            r, a = self.modrm(16, seg); t = f'mov {SEG[r]}, {a}'
        elif op == 0x8d:
            r, a = self.modrm(sz, seg); t = f'lea {regs[r]}, {a}'
        elif op == 0x8f:
            r, a = self.modrm(sz, seg); t = f'pop {a}'
        elif op == 0x90:
            t = 'nop'
        elif 0x91 <= op <= 0x97:
            t = f'xchg {regs[0]}, {regs[op & 7]}'
        elif op == 0x98:
            t = 'cwde' if o32 else 'cbw'
        elif op == 0x99:
            t = 'cdq' if o32 else 'cwd'
        elif op == 0x9a:
            o = self.w(); s = self.w(); t = f'call far {s:#x}:{o:#x}'
        elif op in (0xa0, 0xa1, 0xa2, 0xa3):
            a = f'[{seg + ":" if seg else ""}{self.w():#x}]'
            rr = 'al' if op & 1 == 0 else regs[0]
            t = f'mov {rr}, {a}' if op < 0xa2 else f'mov {a}, {rr}'
        elif 0xa4 <= op <= 0xaf and op not in (0xa8, 0xa9):
            n = {0xa4: 'movs', 0xa6: 'cmps', 0xaa: 'stos', 0xac: 'lods', 0xae: 'scas'}[op & 0xfe]
            t = rep + n + ('b' if op & 1 == 0 else 'd' if o32 else 'w')
        elif op == 0xa8:
            t = f'test al, {self.b():#x}'
        elif op == 0xa9:
            t = f'test {regs[0]}, {imm():#x}'
        elif 0xb0 <= op < 0xb8:
            t = f'mov {R8[op & 7]}, {self.b():#x}'
        elif 0xb8 <= op < 0xc0:
            t = f'mov {regs[op & 7]}, {imm():#x}'
        elif op in (0xc0, 0xc1, 0xd0, 0xd1, 0xd2, 0xd3):
            r, a = self.modrm(8 if op in (0xc0, 0xd0, 0xd2) else sz, seg)
            c = self.b() if op in (0xc0, 0xc1) else 1 if op in (0xd0, 0xd1) else 'cl'
            t = f'{SHF[r]} {a}, {c}'
        elif op == 0xc2:
            t = f'ret {self.w():#x}'
        elif op == 0xc3:
            t = 'ret'
        elif op in (0xc4, 0xc5):
            r, a = self.modrm(16, seg); t = f'{"les" if op == 0xc4 else "lds"} {R16[r]}, {a}'
        elif op in (0xc6, 0xc7):
            r, a = self.modrm(8 if op == 0xc6 else sz, seg)
            t = f'mov {a}, {(self.b() if op == 0xc6 else imm()):#x}'
        elif op == 0xc8:
            t = f'enter {self.w():#x}, {self.b()}'
        elif op == 0xc9:
            t = 'leave'
        elif op == 0xca:
            t = f'retf {self.w():#x}'
        elif op == 0xcb:
            t = 'retf'
        elif op == 0xcd:
            t = f'int {self.b():#x}'
        elif op == 0xe8:
            d = self.sw(); t = f'call {(self.ip() + d) & 0xffff:#x}'
        elif op == 0xe9:
            d = self.sw(); t = f'jmp {(self.ip() + d) & 0xffff:#x}'
        elif op == 0xeb:
            d = self.sb(); t = f'jmp {self.ip() + d:#x}'
        elif op in (0xe2, 0xe3):
            d = self.sb(); t = f'{"loop" if op == 0xe2 else "jcxz"} {self.ip() + d:#x}'
        elif op in (0xf6, 0xf7):
            s = 8 if op == 0xf6 else sz
            r, a = self.modrm(s, seg)
            n = ['test', 'test', 'not', 'neg', 'mul', 'imul', 'div', 'idiv'][r]
            t = f'{n} {a}, {(self.b() if s == 8 else imm()):#x}' if r < 2 else f'{n} {a}'
        elif op in (0xf8, 0xf9, 0xfa, 0xfb, 0xfc, 0xfd):
            t = ['clc', 'stc', 'cli', 'sti', 'cld', 'std'][op - 0xf8]
        elif op in (0xfe, 0xff):
            r, a = self.modrm(8 if op == 0xfe else sz, seg)
            n = ['inc', 'dec', 'call', 'call far', 'jmp', 'jmp far', 'push', '?'][r]
            t = f'{n} {a}'
        elif op == 0x0f:
            op2 = self.b()
            if 0x80 <= op2 < 0x90:
                d = self.sw(); t = f'{JCC[op2 - 0x80]} {(self.ip() + d) & 0xffff:#x}'
            elif op2 in (0xb6, 0xb7, 0xbe, 0xbf):
                r, a = self.modrm(8 if op2 in (0xb6, 0xbe) else 16, seg)
                t = f'{"movzx" if op2 < 0xbe else "movsx"} {regs[r]}, {a}'
            elif 0x90 <= op2 < 0xa0:
                r, a = self.modrm(8, seg); t = f'set{JCC[op2 - 0x90][1:]} {a}'
            elif op2 == 0xaf:
                r, a = self.modrm(sz, seg); t = f'imul {regs[r]}, {a}'
            elif op2 in (0xa0, 0xa1, 0xa8, 0xa9):
                t = f'{"push" if op2 in (0xa0, 0xa8) else "pop"} {"fs" if op2 < 0xa8 else "gs"}'
        if t is None:
            self.p = start + 1
            t = f'db {op:#04x}'
        return t, self.d[start:self.p]


def listing(data, off, count, ip, stop_at_ret=False):
    d, out = Dis(data, off, ip), []
    for _ in range(count):
        at = d.ip()
        t, raw = d.one()
        out.append(f'{at:05x}  {raw.hex(" "):<24} {t}')
        if stop_at_ret and (t.startswith(('ret', 'retf', 'jmp ')) and not t.startswith('jmp word')):
            break
    return out


def ds2_request_arms(path):
    data = open(path, 'rb').read()
    table = [struct.unpack_from('<H', data, DS2_OVR35 + DS2_REQ_TABLE + 2 * i)[0] for i in range(DS2_REQ_CODES)]
    return data, table


def main(argv):
    if argv and argv[0] == '--ds2-request':
        import gamedirs
        import paths
        exe = gamedirs.find(gamedirs.data_dir('ds2', paths.DS2_DATA), 'DSUN.EXE')
        data, table = ds2_request_arms(exe)
        for n in map(int, argv[1:]):
            ip = table[n - 1]
            print(f'== REQUEST {n}: cs:{ip:#x}')
            print('\n'.join(listing(data, DS2_OVR35 + ip, 40, ip, stop_at_ret=True)))
        return 0
    path, off = argv[0], int(argv[1], 0)
    count = int(argv[2], 0) if len(argv) > 2 else 40
    ip = int(argv[argv.index('--ip') + 1], 0) if '--ip' in argv else off
    print('\n'.join(listing(open(path, 'rb').read(), off, count, ip)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
