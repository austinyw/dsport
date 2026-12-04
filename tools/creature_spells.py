"""DS1 creature spell sets and their casts, read from DSUN.EXE (OKF /gameplay/creature-spell-sets.md).

A monster with spell set s > 0 knows the set's spells (DSSP<SPIN id>.SPL, tools/spells.py) and gets them memorised
as many times as DSUN.EXE gives it casts: for spell levels 1-9 the slots of its classes (6798:0B32, rows at DS:0678
chosen by the class code's byte at DS:0664), scaled by current / record hit points, dealt one cast at a time to the
set's spells in order, round and round, while their level has slots left (6798:071C). Exe reference: yuan-ti
dsun-exe-reference.md, "A creature's casts"; yuan-ti CombatRules.SpellSlots.

    creature_spells.py --selftest [DSUN.EXE]
"""
import os, struct, sys
from gff import game_file

import paths, spells

SETS_SEG, SETS_OFF, SETS = 0x3FB9, 0x110, 10       # 10 sets of 7 int16 (SPIN id - 1, -1 empty); set 0 empty
DGROUP_FILE = 0x490A0 - 0x740                      # DS:0000 in the file (rules.py STR carry table DS:0740 = 0x490a0)
CLASS_ROWS, CLASS_CODES = 0x664, 20                # DS:0664 + class code: row numbers, low and high nibble
SLOT_ROWS = 0x678                                  # DS:0678 + 2*row: bits 8-11 max, 4-7 offset, 0 parity
HUMAN = 1                                          # DS race code (rules.RACES)


def exe_path():
    return game_file(paths.DS1_DATA, 'DSUN.EXE')


class CastRules:
    def __init__(self, exe=None):
        b = open(exe or exe_path(), 'rb').read()
        hdr = struct.unpack_from('<H', b, 8)[0] * 16        # MZ e_cparhdr
        base = hdr + SETS_SEG * 16 + SETS_OFF
        self.sets = [[v + 1 for v in struct.unpack_from('<7h', b, base + 14 * s) if v >= 0] for s in range(SETS)]
        self.class_rows = list(b[DGROUP_FILE + CLASS_ROWS:DGROUP_FILE + CLASS_ROWS + CLASS_CODES])
        rows = struct.unpack_from('<16H', b, DGROUP_FILE + SLOT_ROWS)
        self.rows = [((w >> 8) & 15, (w >> 4) & 15, w & 1) for w in rows]   # (max, offset, parity)

    def row_slots(self, row, value, level):
        mx, off, par = self.rows[row]
        n = value - (value + par) // 2 - (level + off - 1)
        if n == 1 and ((value & 1) ^ par) == 0:
            n = 2
        return max(0, min(mx, n))

    def slots(self, classes, wis, race=0):
        """Slots per spell level 1-9 for [(class code, level)]; a human's later classes count only while below
        its first's level."""
        out = [0] * 9
        for k, (code, lv) in enumerate(classes):
            if k and race == HUMAN and lv >= classes[0][1]:
                continue
            byte = self.class_rows[code] if 0 <= code < CLASS_CODES else 0
            for r, value in ((byte & 15, lv), (byte >> 4, wis)):
                if r:
                    for s in range(9):
                        out[s] += self.row_slots(r, value, s + 1)
        return out

    def casts(self, monster, hp=None):
        """[(SPIN id, casts)] in set order for a monsters.json record, at current hit points `hp` (default the
        record's). Spells whose level has no slot get 0."""
        ids = self.sets[monster.get('spell_set') or 0] if (monster.get('spell_set') or 0) < SETS else []
        # set 9 (Vrock) is Armor (id 1) x7, a placeholder with no DSSP SPL; its class (code 9) has no slots anyway
        ids = [i for i in ids if i in spells.SPELLS]
        if not ids:
            return []
        rec = max(1, monster.get('hp') or 1)
        scale = (min(hp if hp is not None else rec, rec) << 8) // rec
        left = [(n * scale) >> 8 for n in self.slots([tuple(c) for c in monster.get('classes') or []],
                                                      monster.get('wis') or 0, monster.get('race') or 0)]
        got = {i: 0 for i in ids}
        while True:
            dealt = False
            for i in ids:
                lv = spells.SPELLS[i][2] - 1
                if left[lv]:
                    left[lv] -= 1
                    got[i] += 1
                    dealt = True
            if not dealt:
                return [(i, got[i]) for i in ids]

    def memorised(self, monster):
        """CRE spell list for make_cre: [(SPL resref, IE type 0 priest / 1 wizard, level 0-based, casts)]."""
        out = []
        for i, n in self.casts(monster):
            _name, kind, level = spells.SPELLS[i][:3]
            out.append((spells.resref(i), 1 if kind == spells.WIZARD else 0, level - 1, n))
        return out


def dump(cre):
    """{SPL resref: (type, level 0-based, memorised casts)} from a CRE V1.0's spell sections, checking that every
    memorisation entry's slots match its memorised spells and every known spell has its entry."""
    ko, kn, io, inn, mo, mn = struct.unpack_from('<6I', cre, 0x2A0)
    mem = [cre[mo + 12 * k:mo + 12 * k + 8].rstrip(b'\0').decode() for k in range(mn)]
    out = {}
    for k in range(kn):
        res, lv, kind = struct.unpack_from('<8sHH', cre, ko + 12 * k)
        out[res.rstrip(b'\0').decode()] = (kind, lv, 0)
    seen = set()
    for k in range(inn):
        lv, slots, _s2, kind, first, n = struct.unpack_from('<HHHHII', cre, io + 16 * k)
        assert (kind, lv) not in seen and slots == n, (kind, lv, slots, n)
        seen.add((kind, lv))
        for res in mem[first:first + n]:
            assert out[res][:2] == (kind, lv), res
            out[res] = (kind, lv, out[res][2] + 1)
    assert all(v[:2] in seen for v in out.values())
    return out


def selftest(exe=None):
    r = CastRules(exe)
    assert r.sets[1] == [9, 28, 19, 46, 59], r.sets[1]
    assert r.sets[8] == [79, 87, 96, 115], r.sets[8]
    assert r.rows[1:5] == [(5, 0, 0), (3, 3, 1), (9, 0, 0), (3, 6, 0)], r.rows
    # Celgor's "Defiler" (296): defiler 9, set 1, Wisdom 12. Row 1: 9 - 4 - (s - 1) = 5 4 3 2 1 casts of levels
    # 1-5, one spell per level, so Magic Missile 5, Fireball 3, Melf's Acid Arrow 4, Ice Storm 2, Cone of Cold 1.
    celgor = {'spell_set': 1, 'classes': [[18, 9]], 'hp': 18, 'wis': 12, 'race': 1}
    assert r.slots([(18, 9)], 12) == [5, 4, 3, 2, 1, 0, 0, 0, 0]
    assert r.casts(celgor) == [(9, 5), (28, 3), (19, 4), (46, 2), (59, 1)], r.casts(celgor)
    assert r.casts(celgor, hp=9) == [(9, 2), (28, 1), (19, 2), (46, 1), (59, 0)], r.casts(celgor, hp=9)
    # the exe's example: a level 5 preserver gets 3, 2 and 1 casts of levels 1-3; at half its hit points 1 and 1
    assert r.slots([(11, 5)], 12)[:4] == [3, 2, 1, 0]
    assert r.casts({'spell_set': 5, 'classes': [[11, 5]], 'hp': 10}, hp=5) == [(9, 1), (23, 1), (33, 0), (54, 0)]
    # Father Garyn: druid 7, Wisdom 12, set 8: row 3 gives 4 3 2 1 (+ Wisdom row 4: none at 12)
    assert r.casts({'spell_set': 8, 'classes': [[4, 7]], 'hp': 28, 'wis': 12}) == [(79, 4), (87, 3), (96, 2), (115, 1)]
    # Wyverns (set 8, no class) and class code 9 (Vrock, set 9) get no slots
    assert r.casts({'spell_set': 8, 'classes': [], 'hp': 42}) == [(79, 0), (87, 0), (96, 0), (115, 0)]
    assert r.casts({'spell_set': 9, 'classes': [[9, 8]], 'hp': 40}) == []
    assert r.memorised(celgor)[1] == ('DSSP028', 1, 2, 3)
    # the CRE lists them: known once, memorised per cast, one memorisation entry per level
    from ie import formats as F
    tpl = open(os.path.join(paths.DEMO, 'override', 'rabbit.cre'), 'rb').read()
    cre = F.make_cre(tpl, -1, 0x7000, hp=18, levels=[9], spells=r.memorised(celgor))
    assert dump(cre) == {'DSSP009': (1, 0, 5), 'DSSP019': (1, 1, 4), 'DSSP028': (1, 2, 3), 'DSSP046': (1, 3, 2),
                         'DSSP059': (1, 4, 1)}, dump(cre)
    print('creature_spells selftest: ok')
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--selftest']:
        sys.exit(selftest(sys.argv[2] if len(sys.argv) > 2 else None))
    sys.exit(__doc__)
