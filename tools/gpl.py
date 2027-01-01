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

# Instructions the writers forgot and no line of the same chunk holds, for the same readers: (tag, num) ->
# [(address, name, args) of the instruction they follow (args None: any, for a call in them never compares equal),
# [(op, name, args), ...]]. The new ones get the addresses inside
# that instruction, one byte each; ('here', n) in args is the address of the n-th new one.
# DS1 GPL 58 (the Drajian messenger, 194): gflag[245] says he has left or died, but only MAS 9, read when the party
# enters region 09, arms the sight handler of 1297 for it (0x0063: Hototo's ambush, GPL 133). Who stayed in the region
# never met him. Each of the three places that set the flag now arms it, under MAS 9's own test that the ambush has not
# been yet (task ds1-dagger-ambush-needs-reentry).
_AMBUSH = [(0x18, 'ACCUM', [('bin', (('var', 'gflag', 339), '==', ('num', 0)))]), (0x3e, 'IF', [('here', 3)]),
           (0x1b, 'CREATE_INLOS_TRIGGER', [('num', 1), ('num', 133), ('name', 1297), ('num', 15)]), (0x67, 'ENDIF', [])]
# DS1 GPL 204 (the Rebel Mindhome, 51, D1RG1E): 0x05c9 pays 5,000 XP for peace with the First Mindhome and sets gflag[695],
# which only the First Mindhome reads. The folk who are still 51 gave the thanks and the XP again at each talk, or asked
# for the spiders once more. With the flag set they now say what GPL 196 says then (0x1772: "Excuse us, but we're anxious
# to rejoin the First Mindhome."), before any other test but the one for violence (task ds1-mindhome-award-repeats).
_REJOIN = [(0x18, 'ACCUM', [('var', 'gflag', 695)]), (0x3e, 'IF', [('here', 6)]), (0x14, 'CALL_GLOBAL', [('num', 0x1772), ('num', 196)]),
           (0x4f, 'PRINT_STRING', [('num', 115), ('var', 'gstr', 2)]), (0x4f, 'PRINT_STRING', [('num', 115), ('var', 'gstr', 3)]),
           (0x31, 'EXIT_GPL', []), (0x67, 'ENDIF', [])]
# DS1 MAS 26 (the elven caravan): Alhena comes after the final battle (gflag[138]) when someone nears 1307, which only
# GPL 28@0x0260 arms, and the region calls that only for a party that came by the genie's crystal (gflag[93]). Now any
# arrival after the victory arms it, until she has come (gflag[163]) and unless the caravan is hostile (gflag[123]).
# The user's decision, 2026-12-26 (ds1-alhena-campfire-on-foot).
_flag = lambda n, v: ('bin', (('var', 'gflag', n), '==', ('num', v)))
_ALHENA = [(0x18, 'ACCUM', [('bin', (('bin', (_flag(138, 1), '&&', _flag(163, 0))), '&&', _flag(123, 0)))]),
           (0x3e, 'IF', [('here', 3)]), (0x1b, 'CREATE_INLOS_TRIGGER', [('num', 1308), ('num', 28), ('name', 1307), ('num', 20)]),
           (0x67, 'ENDIF', [])]
# the Strength of who works at the grate, in a variable as GPL 138@0x0160 has it: only then does the port ask the game for it
_STRENGTH = (0x16, 'SET', [('var', 'lnum', 2), ('field', ('special', 0x25), (23,))])
# DS2 GPL 245 (the yuan-ti temple, D2RG37): "The party has vanquished the yuan-ti! They each gain 125,000 experience!"
# (0x0713) has no AWARD behind it, as the other pages that name an amount have, and nothing remembers that it was told: the
# conche's way calls 0x04ed twice (GPL 256@0x04ab, 246@0x00d1), El's death (246@0x074f) and each later dying handler
# once more. It pays now, and gflag[764] lets it come once. "Surrakina's warriors disperse" has a flag of its own,
# gflag[763], for they may come after the victory: it is cleared where they arrive (245@0x027a, 246@0x0033).
# Both are in OWN_FLAGS (ds2-conche-victory-pages-xp).
# DS2 gflags that only ADDED uses. `gpl.py GPLDATA.GFF` checks that no original chunk does: gflag[759], tried first, is
# MAS 50's (region 32) and either event would have shut the other out. The originals end at gflag[762].
OWN_FLAGS = (763, 764)
_set = lambda n, v: (0x16, 'SET', [('var', 'gflag', n), ('num', v)])
_VANQUISHED = [((0x27a, 'TELEPORT', None), [_set(763, 0)]),
               ((0x70f, 'IF', None), [(0x18, 'ACCUM', [_flag(764, 0)]), (0x3e, 'IF', [('num', 0x75f)])]),
               ((0x713, 'PRINT_STRING', None), [_set(764, 1)]),
               ((0x75d, 'PRINT_STRING', None), [(0x21, 'AWARD', [('num', 32766), ('num', 125000)]), (0x67, 'ENDIF', []),
                                                (0x18, 'ACCUM', [_flag(763, 0)]), (0x3e, 'IF', [('num', 0x81f)])]),
               # the page's own IF ends one ENDIF earlier (REWRITES), the old ENDIF closes the new IF
               ((0x81a, 'PRINT_STRING', None), [_set(763, 1), (0x67, 'ENDIF', [])])]
ADDED = {('GPL ', 245): _VANQUISHED, ('GPL ', 246): [((0x33, 'TELEPORT', None), [_set(763, 0)])],
         ('MAS ', 26): [((0x13c, 'CREATE_USEWITH_TRIGGER', [('name', 1350), ('name', 1344), ('num', 1), ('num', 83)]), _ALHENA)],
         ('GPL ', 58): [((a, 'SET', [('var', 'gflag', 245), ('num', 1)]), _AMBUSH) for a in (0x1a, 0x99, 0xcc)],
         ('GPL ', 204): [((0x1e, 'SET', None), _REJOIN)],
         # DS1 GPL 110 (the city's guards at the oasis, see REWRITES): twelve of them share the handler, and those who see the
         # party in the same tick would each open the page. The one who speaks ends the trigger; the warning sets it anew (0x00ed)
         ('GPL ', 110): [((0x1e, 'SHOW_PIC', [('num', 28)]), [(0x1d, 'CLEAR_LOS', [('var', 'gname', 6)])])],
         # DS1 GPL 137 (the sewer grate): a hacked lock opens it, as a picked one does (0x0993, 0x0998)
         ('GPL ', 137): [((0xa14, 'PRINT_STRING', [('num', 98), ('str', '. ')]),
                          [(0x4f, 'PRINT_STRING', [('num', 98), ('var', 'lstr', 0)]), (0x16, 'SET', [('var', 'gflag', 505), ('num', 1)])]),
                         ((0xa97, 'SET', None), [_STRENGTH]),
                         ((0xb50, 'IF', None), [(0x16, 'SET', lambda Instr: [('var', 'lnum', 1), ('call', Instr(0xb50, 0x52, 'RAND', [('num', 30)]))]),
                                                          _STRENGTH])]}

# Tests and commands the writers got wrong, for the same readers: (tag, num) -> [(address, name, args, new args)], with
# (op, name) behind it if the command itself changes; applied only where the instruction has those args.
# DS1 GPL 62 0x13cd (the final battle at Teaquetzl): Wyrmias (35) is there if he fled before (bit 128 of gnum[52]) or
# bit 64 is clear (0x111c), and is greeted as "all-too familiar" if bit 128 or bit 64 is set. So "Fool! I was able to
# complete my statue without the pieces that I sent you to get!" (bit 128 clear) could never come. Now the party knows
# him if he fled, or if he sent it for the pieces (gflag[285]) and never got them (bit 16 is the finished statue, GPL 72
# 0x1ab0); one who got them keeps the stranger's speech, for "Fool!" would be wrong (ds1-wyrmias-refused-quest-lines).
_bit = lambda n, op: ('bin', (('bin', (('var', 'gnum', 52), '&', ('num', n))), op, ('num', 0)))
# DS1 GPL 137 (the sewer grate, ds1-sewer-grate-hack): "Hack the lock off." is for who has a weapon in the hand, but the
# search for one (0x0a65) also asks for the flag that only the search sets, so it never began. It now runs through; the
# weapon's id goes into its counter (loops.pack_step), where 0x09c5 asks for 1576. The texts name "the weapon", for the port
# has no token for a thing's name. The attack (0x0b5c) asked the grate, an item, for hit points below 220, which always
# holds: it rolls against the attacker's Strength, as "Rip it open." does (0x0a97).
_ROLL = [('bin', (('var', 'lnum', 1), '<', ('var', 'lnum', 2)))]
_GRATE = [(0xa65, 'ACCUM', None, lambda a, Instr: [a[0][1][0]]),
          (0x9c5, 'ACCUM', None, lambda a, Instr: [('bin', (a[0][1][0], '||', ('bin', (('var', 'lnum', 0), '==', ('num', 1576)))))]),
          (0x9e0, 'PRINT_STRING', None, [('num', 98), ('str', ' successfully hacks the lock off with the ')]),
          (0xa0b, 'PRINT_STRING', None, [('num', 98), ('str', 'weapon')]),
          (0xa28, 'PRINT_STRING', None, [('num', 98), ('str', 'weapon')]),
          (0xaa6, 'ACCUM', None, _ROLL), (0xb5c, 'ACCUM', None, _ROLL),
          (0xb9b, 'PRINT_STRING', None, [('num', 98), ('str', ' fails to damage the lock. ')])]
# DS1 GPL 110 0x0001 (the city's guards at the oasis, 59, who come once the druid Arantarl is dead): `SET_OTHER(43) ||
# RANGE(self, 91) < 10` has no brackets, and DS reads left to right: (0 or 1) < 10 always holds, so they left before
# "This oasis belongs to the city." and "Get the bandits!". Now the test means what it says: they keep out of it while
# Arantarl is there or the Announcer (91, who has a scene of his own) is near. gflag[340] says that Arantarl is dead: his
# body still lies there when the party comes back, and GemRB finds it by its name (ds1-oasis-guards-never-speak).
def _guards_keep_out(a, Instr):
    """`x || y < n` as `x && gflag[340] == 0 || (y < n)`; another test (DS2 has one at this address) as it is."""
    t = a[0][1] if a[0][0] == 'bin' else ()
    if len(t) != 5 or (t[1], t[3]) != ('||', '<'):
        return a
    return [('bin', (('bin', (t[0], '&&', _flag(340, 0))), '||', ('bin', t[2:])))]


def _value(n):
    """`v = <expression>` as `v = n`: the statements that read v cannot tell the two apart."""
    return lambda a, Instr: [a[0], ('num', n)]


REWRITES = {('GPL ', 137): _GRATE,
            # DS1 Fields of Draj: MAS 10 brings serf 259 to White Sands on gflag[260] alone.
            # Keep that outer IF and drop RANGE < 14 so no second serf stays behind (as at 0x0fde).
            ('GPL ', 60): [(0x0cd8, 'ACCUM', None, [('num', 1)])],
            ('GPL ', 110): [(0x1, 'ACCUM', None, _guards_keep_out)],
            ('GPL ', 62): [(0x13cd, 'ACCUM', [('bin', (_bit(128, '>'), '||', _bit(64, '>')))],
                            [('bin', (_bit(128, '>'), '||', ('bin', (('bin', (('var', 'gflag', 285), '==', ('num', 1))),
                                                                     '&&', _bit(16, '==')))))])],
            # DS2 GPL 129 (Acar's secrets, D2RG32): he asks "Is it worth 200$ to you?", turns away who has less
            # (0x16c0), and then ADDS the price; every other seller passes it times -1 (ds2-acar-price-pays-party)
            ('GPL ', 129): [(0x1732, 'CHANGE_MONEY', [('var', 'lbignum', 0)], [('bin', (('num', -1), '*', ('var', 'lbignum', 0)))])],
            # DS2 GPL 35 (84 waits at the chest for the berries): `lnum[2] = RANGE(gname[6], name(-2202)) < 2` keeps a truth
            # value, 0 or 1, and its two tests ask `< 2` and, behind an ELSE, `< 900`: "This box is empty!" comes at any
            # distance (gap-assign-request-gname-range)
            ('GPL ', 35): [(0x1565, 'SET', None, _value(1))],
            # DS2 GPL 244 wakes still objects (6550, and 6454, 6095, 6097, 6098 in lnum[4]): GET_FIELD 13, the hit points, of
            # an item record is 9999 (DSUN.EXE ovr35+0x2327), so `lnum[7] < 200 && lnum[7] > 10` never holds
            ('GPL ', 244): [(0x017b, 'SET', None, _value(9999)), (0x0874, 'SET', None, _value(9999))],
            ('GPL ', 245): [(0x7ce, 'IF', [('num', 0x81f)], [('num', 0x81e)])],      # see ADDED
            # DS2 GPL 149 (the purse 900 laid down for the thief 60, D2RG32): "Hey, you filthy rat!" is for who takes it
            # while he is near. It hangs on LOOK, but both places that end it (GPL 147@0x01f4, GPL 133@0x0195) switch
            # PICKUP off (ds2-stolen-purse-pickup)
            ('GPL ', 149): [(0x326, 'CREATE_LOOK_TRIGGER', [('num', 468), ('num', 147), ('name', 900)],
                             [('num', 468), ('num', 147), ('name', 900)], (0x6c, 'CREATE_PICKUP_TRIGGER'))]}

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
# DS2 GPL 178@0x02a4: the talk of 173 alone (MAS 51); bit 64 of her field 25 says that she is on her way to look for the
#   Lord Warrior (GPL 173@0x02f0 sets it on her): "Come talk to me when I return."
OBJECTS = {
    ('MAS ', 14): [(0xdd, 'FOLLOW', ('var', 'gname', 8), ('name', 12))],
    ('GPL ', 52): [(0x201f, 'ACCUM', ('var', 'gname', 6), ('name', 28))],
    ('GPL ', 92): [(0x1115, 'ACCUM', ('var', 'gname', 7), ('name', 79))],
    ('GPL ', 93): [(0x145e, 'CREATE_INLOS_TRIGGER', ('var', 'gname', 8), ('name', 59))],
    ('GPL ', 137): [(0x10b0, 'ACCUM', ('special', 40), ('special', 44))],
    # DS2: the pedestal with the last bust, the only one whose USE is 101@0x0483 (GPL 100@0x067a)
    # ... the sarcophagi whose USE is 16@0x0357 are 3026, which another branch serves, and 1344 (MAS 67@0x008f, 0x0497)
    ('GPL ', 16): [(0x052b, 'SET_OTHER', ('var', 'gname', 7), ('name', 1344)),
                   (0x059c, 'SET_OTHER', ('var', 'gname', 7), ('name', 1344))],
    # ... the spray bottle, the only item whose USE reaches it
    ('GPL ', 119): [(0x082e, 'REQUEST', ('var', 'gname', 7), ('name', 30053))],
    # ... the chest that the RANGE at 0x1565 has just found (REWRITES drops that RANGE)
    ('GPL ', 35): [(0x1574, 'SET_OTHER', ('var', 'gname', 8), ('name', 2202))],
    # ... the mound its loop's RANGE has just found (0x0157, 0x01fa)
    ('GPL ', 244): [(0x018a, 'SET', ('special', 40), ('obj', 6550))],
    # ... the opened chest 325@0x088c has just made "other"
    ('GPL ', 325): [(0x08cb, 'GIVE', ('var', 'gname', 12), ('name', 2210))],
    ('GPL ', 101): [(0x04fa, 'CREATE_NOORDERS_TRIGGER', ('var', 'gname', 7), ('name', 3202))],
    ('GPL ', 178): [(0x2a4, 'ACCUM', ('special', 40), ('obj', 173))],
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
            for i in insts:
                if any(f'gflag[{f}]' in i['line'] for f in OWN_FLAGS):
                    print(f'  CLASH {tag}{n} uses a flag of OWN_FLAGS: {i["addr"]:05x} {i["line"].strip()}')
            if a.o:
                os.makedirs(a.o, exist_ok=True)
                with open(os.path.join(a.o, f'{tag.strip().lower()}{n:03d}.gpl'), 'w', encoding='utf-8') as f:
                    f.write(listing(insts) + '\n')
        print(f'{tag}: {ok} clean, {bad} failed')
