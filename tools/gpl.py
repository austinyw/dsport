"""GPL disassembly front-end over our GFF reader (decoder vendored from yuan-ti)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
from vendor.gpl_parser import disassemble_gpl, decoded_cleanly


# DS2's SEARCH reads an expression for field types 0-5 and 9 (DSUN.EXE file 0xCD88: the type
# indexes a 10-entry jump table directly); DS1 uses GPLX codes 0x10-0x19, expression for 10 12 13 14.
DS2_EXPR_TYPES = {0, 1, 2, 3, 4, 5, 9}


def field_types(gpldata: GFF) -> bytes:
    """Per-field SEARCH types in DS1's GPLX codes. DS1: GPLX 1 [0x3DE:0x441] in GPLDATA.
    DS2 has no GPLX: its table is FNFO 2 in OBJEX.GFF (loaded to DS:60ED, max 0x62 bytes),
    mapped here to 0x10 (expression follows) or 0x11 (none) so both decoders stay unchanged."""
    if 1 in gpldata.types.get('GPLX', {}):
        return gpldata.get('GPLX', 1)[0x3DE:0x3DE + 0x63]
    objex = game_file(os.path.dirname(gpldata.path), 'OBJEX.GFF')
    if os.path.exists(objex):
        g = GFF(objex)
        if 2 in g.types.get('FNFO', {}):
            return bytes(0x10 if t in DS2_EXPR_TYPES else 0x11 for t in g.get('FNFO', 2))
    return b''


# Fixes to shipped bytecode the original interpreter rejects: (tag, num) -> [(offset, expected, fixed)].
# A patch applies only when `expected` is at `offset`, so other data (DS1's GPL 37) is untouched.
# At the chunk's end `fixed` may be longer than `expected`: added code, which moves nothing.
# DS2 GPL 37 0xD37: `77 B3 80 27 01 19` (BYTE -= on obj_special(0x27).25) has marker B3 where an
# object reference needs B1; DS2's evaluator (DSUN.EXE file 0xF738) sends B3 to its error stub, so
# the game aborted the peacekeeper's talk there and never saved field 25 bits 0-1 (the NPC's copy of
# gflag[31]/gflag[93], loaded back at 0xA44). Fixed, the tail clears those bits and sets them to 3.
# DS1 GPL 100 0x684: when the party leaves the Lava Rifts ranger (21), the original arms him again with entry 86, the
# scene of the hermit (81), copied from the line for 81 at 0x693. Fixed: 445, his own, as MAS 27 registers him (task
# ds1-hermit-scene-at-ranger; DS2's GPL 100 has other bytes there).
# DS1 GPL 68 0xAA: with the pith extract delivered (gnum[55] == 2) Linara says one line of thanks (local sub 0x134E) and
# has no menu, so "Jasmine is alive. She gave me this book." could never be said. Fixed: a sub added behind the chunk's
# end (0x1CA4) says the thanks, sets the topics of her general menu as 0xD1 does, without the greeting "What brings you
# to this accursed place?" and the answer to it (lflag[4]), and runs that menu, 0x122 (task
# ds1-linara-jasmine-book-dead-end).
PATCHES = {('GPL ', 37): [(0xD37, bytes.fromhex('77b380270119e2b180270119dd8f03e1'),
                                  bytes.fromhex('77b180270119e2b180270119dd8f03e1'))],
           ('GPL ', 100): [(0x684, bytes.fromhex('1b00560064910015'), bytes.fromhex('1b01bd0064910015'))],
           ('GPL ', 68): [(0xAA, bytes.fromhex('13134e3f00c31887'), bytes.fromhex('131ca43f00c31887')),
                          (0x1C98, bytes.fromhex('4f006286024f006286033131'),       # the chunk's last 12 bytes
                           bytes.fromhex('4f006286024f006286033131' '13134e'        # 1CA4 the thanks
                                         '168f008e01' '18cd0130d78f01'              # 1CA7 lflag[1] = gflag[304] == 1
                                         '3e1cbb' '168f018e01' '67'
                                         '168f018e02' '168f018e03' '130122' '15'))]}  # 1CBC two topics, the menu, return

# Orders the writers forgot, for the IR readers (gplir.Chunk): (tag, num) -> [(after, copy, at)]: the instruction of
# address `copy` is repeated behind the one of address `after`, with the address `at` (inside the operands of `after`,
# so nothing jumps to it). The three (address, name) pairs must match, so DS2's chunk of the same number is untouched.
# DS1 GPL 141 (Kurzak's patrol): case 99, the alarm, teleports him to the party and orders HUNT, but unlike the other
# cases without a waypoint it does not set lflag[1] ("no walk"): GOXY to the cell of the unset lnum[0], lnum[1], (0, 0),
# followed the attack, or gnum[91] became 100 and the loop had no end (task ds1-kurzak-alarm-loop).
REPEATS = {('GPL ', 141): [((0x163, 'CREATE_INLOS_TRIGGER'), (0x1c, 'SET'), 0x16b)]}

# Which object an engine register holds at one place, where the reader of the IR cannot see it or the writers named the
# wrong register (task ds1-untranslated-sites-rest): (tag, num) -> [(address, command, expression, what it means)].
# Address, command and expression must all match, so DS2's chunk of the same number is untouched. All of DS1:
# MAS 14: `SET_OTHER(name(-12)) == 1`, gflag[38] (he goes with the party), then FOLLOW(gname[5], gname[8]). SET_OTHER fills
#   gname[12] only, gname[8] is left from the region before: the writers mean 12, as GPL 7's FOLLOW(gname[5], name(-12)).
# GPL 52@0x201f: the talk and sight handler of 28 alone (0x1f74): is his master 26 in sight of him?
# GPL 92@0x1115: the attack handler of 79 alone (0x107b): gname[7] is the 79 that was hit.
# GPL 93@0x145e: the NOORDERS handler that GPL 93@0x1374 gives the guard 59 it found; what he reads is his own trigger.
# GPL 137@0x10b0: which face shouts "Sound the alarm!". Every other test of this routine asks gname[12], who it is about
#   (0x0fe3 prints 'The templar' for 37); gname[8] is whoever the last distance found.
OBJECTS = {
    ('MAS ', 14): [(0xdd, 'FOLLOW', ('var', 'gname', 8), ('name', 12))],
    ('GPL ', 52): [(0x201f, 'ACCUM', ('var', 'gname', 6), ('name', 28))],
    ('GPL ', 92): [(0x1115, 'ACCUM', ('var', 'gname', 7), ('name', 79))],
    ('GPL ', 93): [(0x145e, 'CREATE_INLOS_TRIGGER', ('var', 'gname', 8), ('name', 59))],
    ('GPL ', 137): [(0x10b0, 'ACCUM', ('special', 40), ('special', 44))],
}


def chunk(gpldata: GFF, tag: str, num: int) -> bytes:
    """A GPL/MAS chunk's bytecode with PATCHES applied: every decoder reads chunks through this."""
    data = gpldata.get(tag, num)
    for off, old, new in PATCHES.get((tag, num), ()):
        if data[off:off + len(old)] == old:
            data = data[:off] + new + data[off + len(new):]
    return data


def disasm(gpldata: GFF, tag: str, num: int):
    return disassemble_gpl(chunk(gpldata, tag, num), field_types(gpldata))


def listing(insts):
    out = []
    for i in insts:
        a = f'{i["addr"]:05x}' if i['addr'] >= 0 else ' ' * 5
        out.append(f'{a}  {"  " * i["depth"]}{i["line"]}')
    return '\n'.join(out)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('gpldata'); ap.add_argument('-o', help='dump dir')
    a = ap.parse_args()
    g = GFF(a.gpldata)
    for tag in ('GPL ', 'MAS '):
        ok = bad = 0
        for n in sorted(g.types.get(tag, {})):
            insts = disasm(g, tag, n)
            if decoded_cleanly(insts):
                ok += 1
            else:
                bad += 1; print(f'  FAIL {tag}{n}: {insts[-1]["line"]}')
            if a.o:
                os.makedirs(a.o, exist_ok=True)
                with open(os.path.join(a.o, f'{tag.strip().lower()}{n:03d}.gpl'), 'w', encoding='utf-8') as f:
                    f.write(listing(insts) + '\n')
        print(f'{tag}: {ok} clean, {bad} failed')
