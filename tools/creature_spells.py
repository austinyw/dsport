"""DS1 and DS2 creature spell sets and their casts, read from DSUN.EXE (OKF /gameplay/creature-spell-sets.md).

A monster with spell set s > 0 knows the set's spells (DSSP<SPIN id>.SPL, tools/spells.py) and gets them memorised
as many times as DSUN.EXE gives it casts: for spell levels 1-9 the slots of its classes (DS1 6798:0B32 / DS2 ovr8
0x0910, rows chosen by the class code's byte), scaled by current / record hit points, dealt one cast at a time to
the set's spells in order, round and round, while their level has slots left (DS1 6798:071C / DS2 ovr8 0x0059).
DS2 caps it: each set position dealt at least once gets exactly 2 casts (ovr8 cs:0x0236 sets the counter to 1
before every inc).

    creature_spells.py --selftest [DSUN.EXE]
"""
import os, struct, sys
from gff import game_file

import paths, spells

SETS_SEG, SETS_OFF, SETS = 0x3FB9, 0x110, 10       # DS1: 10 sets of 7 int16 (SPIN id - 1, -1 empty); set 0 empty
DGROUP_FILE = 0x490A0 - 0x740                      # DS1 DS:0000 in the file (rules.py STR carry DS:0740 = 0x490a0)
CLASS_ROWS, CLASS_CODES = 0x664, 20                # DS1 DS:0664 + class code: row numbers, low and high nibble
SLOT_ROWS = 0x678                                  # DS1 DS:0678 + 2*row: bits 8-11 max, 4-7 offset, 0 parity
# DS1 psionic sets (record +0x46, 1-9): 37F0:001C + 10 * (set - 1), 10 bytes, power = byte + 139 (SPIN id). The AI
# (6466:0453) draws one of the 10 at random, so a repeat is a weight. Checked against DSUN.EXE by selftest.
PSI_SETS_SEG, PSI_SETS_OFF = 0x37F0, 0x1C
PSI_SETS = {
    1: (140, 165, 139, 147, 140, 139, 147, 140, 140, 147),
    2: (142, 140, 170, 139, 161, 142, 170, 139, 165, 161),
    3: (139, 142, 143, 144, 139, 142, 143, 144, 139, 142),
    4: (170, 170, 164, 161, 170, 161, 164, 161, 170, 161),
    5: (160, 147, 139, 159, 141, 160, 147, 139, 159, 141),
    6: (161, 161, 161, 161, 166, 161, 161, 161, 161, 161),
    7: (163, 164, 164, 164, 164, 161, 161, 161, 161, 161),
    8: (160, 162, 165, 165, 161, 147, 143, 154, 140, 144),
    9: (161,) * 10,
}


def psi_sets(exe=None):
    """{set: 10 SPIN ids} read from DS1's DSUN.EXE (the table above is what --selftest compares it with)."""
    b = open(exe or exe_path(False), 'rb').read()
    base = struct.unpack_from('<H', b, 8)[0] * 16 + PSI_SETS_SEG * 16 + PSI_SETS_OFF
    return {s: tuple(v + 139 for v in b[base + 10 * (s - 1):base + 10 * s]) for s in range(1, 10)}


# DS2 DSUN.EXE file 0x875F4: charrec[64] - 1 indexes 4284:0003. Byte i means
# DS2 SPIN 236+i, stored by both games as DSPS(139+i). Only sets 2-5 have PSP.
DS2_PSI_SETS = {
    2: (159, 164, 165),
    3: (165, 143, 159, 169, 164),
    4: (160, 165, 167, 161, 147, 143, 154, 140),
    5: (146, 148, 163, 170, 166, 167, 169, 172),
}


def ds2_psi_sets():
    """Read the nonempty -1 terminated rows, including those without a funded caster."""
    b = open(exe_path(True), 'rb').read()
    base = struct.unpack_from('<H', b, 8)[0] * 16
    rows = {}
    for s in range(1, 9):
        off, seg = struct.unpack_from('<HH', b, base + 0x42843 + 4 * (s - 1))
        start = base + seg * 16 + off
        row = b[start:b.index(b'\xff', start)]
        if row:
            rows[s] = tuple(139 + v for v in row)
    return rows


def psionic_powers(monster, ds2=False):
    """CRE innate list for make_cre: one memorised copy of each power of a monster's psionic set (the AI casts
    them with SpellNoDecRES, which spends nothing; DSCOMBAT pays from the LOCALS pool DSPSP)."""
    row = (DS2_PSI_SETS if ds2 else PSI_SETS).get(monster.get('psionic_set') or 0)
    return [(f'DSPS{p}', 2, 0, 1) for p in sorted(set(row))] if row and monster.get('psp') else []

# DS2 ovr8 entry[15] (0x0059) / entry[6] (0x09c5) / entry[20] (0x0910): segtab[0x478 >> 3] = 0x429C
DS2_PTRS_SEG, DS2_PTRS_OFF, DS2_SETS, DS2_SET_MAX = 0x429C, 0x14, 13, 15   # 13 far ptrs to -1-ended int16 arrays
DS2_DGROUP_FILE = 0x4D000                          # DS2 DS:0000 in the file
DS2_WIZ_BOUNDS, DS2_CLR_BOUNDS = 0x656, 0x661      # aFirstWizSpellAtLevel / aFirstClSpellAtLevel (11 bytes each)
DS2_WIZ_END, DS2_CLR_END = 0x73, 0xEB              # raw 0..0x72 wizard (SPIN 1..115), 0x73..0xEA cleric (116..235)
DS2_CLASS_ROWS = 0x670                             # DS2 DS:0670 (20 bytes; class 19 = 0x43)
DS2_SLOT_ROWS = 0x684                              # DS2 DS:0684 (16 words)
HUMAN = 1                                          # DS race code (rules.RACES)
# Port decision against DS2's data (ds2-aravinda-spell-slots, user 2026-12-08): DS2 records whose classes are
# replaced, rdff id -> [(class code, level)]. Aravinda (set 6, the only set with cures and Heal) has no class in DS2,
# so the exe deals her no slot. Air Cleric 17 is the lowest priest level whose slots (Wis 10) reach every position
# of set 6, its three 7th-level Symbols included; the element is arbitrary (codes 1-4 share rows and cleric profs).
DS2_PORT_CLASSES = {2: [[1, 17]]}


def port_classes(ds2):
    """{rdff id: classes} the port gives in place of the record's (DS2_PORT_CLASSES; none for DS1)."""
    return DS2_PORT_CLASSES if ds2 else {}


def exe_path(ds2=False):
    return game_file(paths.DS2_DATA if ds2 else paths.DS1_DATA, 'DSUN.EXE')


class CastRules:
    def __init__(self, game=None, exe=None):
        if isinstance(game, str) and game not in ('ds1', 'ds2') and exe is None:
            exe, game = game, None
        self.ds2 = bool(getattr(game, 'ds2', game == 'ds2' or game is True))
        b = open(exe or exe_path(self.ds2), 'rb').read()
        hdr = struct.unpack_from('<H', b, 8)[0] * 16        # MZ e_cparhdr
        if self.ds2:
            ptrs = hdr + DS2_PTRS_SEG * 16 + DS2_PTRS_OFF
            self.sets = []
            for s in range(DS2_SETS):
                off, seg = struct.unpack_from('<HH', b, ptrs + 4 * s)
                base = hdr + seg * 16 + off
                row = []
                for k in range(DS2_SET_MAX):
                    v = struct.unpack_from('<h', b, base + 2 * k)[0]
                    if v == -1:
                        break
                    if v >= 0:
                        row.append(v + 1)
                self.sets.append(row)
            dg = DS2_DGROUP_FILE
            self.wiz_bounds = list(b[dg + DS2_WIZ_BOUNDS:dg + DS2_WIZ_BOUNDS + 11])
            self.clr_bounds = list(b[dg + DS2_CLR_BOUNDS:dg + DS2_CLR_BOUNDS + 11])
            self.class_rows = list(b[dg + DS2_CLASS_ROWS:dg + DS2_CLASS_ROWS + CLASS_CODES])
            rows = struct.unpack_from('<16H', b, dg + DS2_SLOT_ROWS)
        else:
            base = hdr + SETS_SEG * 16 + SETS_OFF
            self.sets = [[v + 1 for v in struct.unpack_from('<7h', b, base + 14 * s) if v >= 0] for s in range(SETS)]
            self.class_rows = list(b[DGROUP_FILE + CLASS_ROWS:DGROUP_FILE + CLASS_ROWS + CLASS_CODES])
            rows = struct.unpack_from('<16H', b, DGROUP_FILE + SLOT_ROWS)
        self.rows = [((w >> 8) & 15, (w >> 4) & 15, w & 1) for w in rows]   # (max, offset, parity)

    def spell_info(self, sid):
        """(IE type 0 priest / 1 wizard, 1-based spell level) for a SPIN id, or (None, 0) if unmapped."""
        if not self.ds2:
            if sid not in spells.SPELLS:
                return None, 0
            _name, kind, level = spells.SPELLS[sid][:3]
            return (1 if kind == spells.WIZARD else 0), level
        raw = sid - 1
        if 0 <= raw < DS2_WIZ_END:
            tbl, kind = self.wiz_bounds, 1
        elif DS2_WIZ_END <= raw < DS2_CLR_END:
            tbl, kind = self.clr_bounds, 0
        else:
            return None, 0
        for lv in range(10, 0, -1):
            if tbl[lv - 1] <= raw:
                return kind, lv
        return kind, 0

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
        s = monster.get('spell_set') or 0
        ids = self.sets[s] if 0 <= s < len(self.sets) else []
        # spells without a 1-9 level are skipped: DS2 levels > 9 (e.g. Wall of Ash 115), DS1 ids not in spells.SPELLS
        ids = [i for i in ids if 1 <= self.spell_info(i)[1] <= 9]
        if not ids:
            return []
        rec = max(1, monster.get('hp') or 1)
        scale = (min(hp if hp is not None else rec, rec) << 8) // rec
        left = [(n * scale) >> 8 for n in self.slots([tuple(c) for c in monster.get('classes') or []],
                                                      monster.get('wis') or 0, monster.get('race') or 0)]
        got = [0] * len(ids)
        while True:
            dealt = False
            for k, i in enumerate(ids):
                lv = self.spell_info(i)[1] - 1
                if left[lv]:
                    left[lv] -= 1
                    got[k] += 1
                    dealt = True
            if not dealt:
                break
        if self.ds2:
            # DS2 ovr8 cs:0x0236 sets the position's counter to 1 right before the inc at cs:0x025D, on every
            # deal: a position dealt at least once ends at 2 casts (slots are still used up round-robin)
            got = [2 if n else 0 for n in got]
        total = dict.fromkeys(ids, 0)
        for k, i in enumerate(ids):
            total[i] += got[k]
        return list(total.items())

    def memorised(self, monster):
        """CRE spell list for make_cre: [(SPL resref, IE type 0 priest / 1 wizard, level 0-based, casts)]."""
        out = []
        for i, n in self.casts(monster):
            kind, level = self.spell_info(i)
            out.append((spells.resref(i), kind, level - 1, n))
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
    if not r.ds2:
        assert psi_sets(exe) == PSI_SETS, psi_sets(exe)
        assert psionic_powers({'psionic_set': 9, 'psp': 60}) == [('DSPS161', 2, 0, 1)]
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
    # set 9 is Armor (id 1) x7: it has a DSSP SPL now, known once with no cast
    assert r.casts({'spell_set': 9, 'classes': [[9, 8]], 'hp': 40}) == [(1, 0)]
    assert r.memorised(celgor)[1] == ('DSSP028', 1, 2, 3)
    # the CRE lists them: known once, memorised per cast, one memorisation entry per level
    from ie import formats as F
    tpl = open(os.path.join(paths.DEMO, 'override', 'rabbit.cre'), 'rb').read()
    cre = F.make_cre(tpl, -1, 0x7000, hp=18, levels=[9], spells=r.memorised(celgor))
    assert dump(cre) == {'DSSP009': (1, 0, 5), 'DSSP019': (1, 1, 4), 'DSSP028': (1, 2, 3), 'DSSP046': (1, 3, 2),
                         'DSSP059': (1, 4, 1)}, dump(cre)
    if exe is None and os.path.isfile(exe_path(True)):
        r2 = CastRules('ds2')
        assert len(r2.sets) == DS2_SETS and r2.sets[0] == []
        assert r2.sets[4] == [8, 9, 13, 25, 29, 37, 43, 54, 63], r2.sets[4]
        assert r2.sets[7] == [120, 122, 141, 151, 189, 199, 209, 212, 223], r2.sets[7]
        assert r2.sets[8] == [119, 122, 141, 131, 143, 159, 152, 172, 189, 181], r2.sets[8]
        assert r2.class_rows[19] == 0x43 and r2.rows[1:5] == [(5, 0, 0), (3, 3, 1), (9, 0, 0), (3, 6, 0)]
        assert r2.spell_info(115) == (1, 10) and r2.spell_info(116) == (0, 1)
        # Draxan (set 7, templar 15, wis 14) and VA Member (set 4, preserver 9, wis 13)
        draxan7 = {'spell_set': 7, 'classes': [[19, 15]], 'hp': 60, 'wis': 14, 'race': 1}
        # 2-cast cap (ovr8 cs:0x0236): the round-robin alone would give 5,5,7,6,5,4,2,1,2
        assert r2.casts(draxan7) == [(i, 2) for i in r2.sets[7]], r2.casts(draxan7)
        va4 = {'spell_set': 4, 'classes': [[11, 9]], 'hp': 24, 'wis': 13, 'race': 1}
        assert r2.casts(va4) == [(i, 2) for i in r2.sets[4]], r2.casts(va4)
        # Preserver 1: its one level-1 slot goes to Grease; positions never dealt stay at 0
        va1 = r2.casts({'spell_set': 4, 'classes': [[11, 1]], 'hp': 5, 'wis': 13, 'race': 1})
        assert va1 == [(8, 2)] + [(i, 0) for i in r2.sets[4][1:]], va1
        # Set 6 has duplicate 195 (Cure Critical Wounds): casts() returns each id once
        set6 = r2.casts({'spell_set': 6, 'classes': [[1, 12]], 'hp': 40, 'wis': 14})
        assert len(set6) == len({i for i, _ in set6}), set6
        # Set 1 skips Wall of Ash (115, level 10)
        assert 115 not in dict(r2.casts({'spell_set': 1, 'classes': [[18, 18]], 'hp': 60, 'wis': 14}))
        # Aravinda's port classes reach every position of set 6; one level less misses a 7th-level Symbol
        arav = {'spell_set': 6, 'classes': DS2_PORT_CLASSES[2], 'hp': 105, 'wis': 10}
        assert all(n for _i, n in r2.casts(arav)), r2.casts(arav)
        assert not all(n for _i, n in r2.casts({**arav, 'classes': [[1, 16]]}))
        cre2 = F.make_cre(tpl, -1, 0x7000, hp=60, levels=[15], spells=r2.memorised(draxan7))
        assert dump(cre2)['DSSP199'] == (0, 4, 2) and dump(cre2)['DSSP223'] == (0, 6, 2), dump(cre2)
    print('creature_spells selftest: ok')
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--selftest']:
        sys.exit(selftest(sys.argv[2] if len(sys.argv) > 2 else None))
    sys.exit(__doc__)
