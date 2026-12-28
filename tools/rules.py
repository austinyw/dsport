"""DS1 character rules as GemRB's native BG2-style chargen tables.

One data spec here -> classes.2da, clskills.2da, races.2da, kitlist.2da, xplevel.2da, xpcap.2da, the HP tables,
ability.2da, abracead/abracerq/abclasrq, abdcscrq/abdcdsrq, dualclas.2da, itemuse.2da, class.ids, race.ids, kit.ids,
strmod/strmodex.2da (DSUN.EXE's STR tables), and the gladiator kit's abilities (clabglad.2da, dsgladpf.spl,
dsgladac.spl).
Names and descriptions need strrefs, so build_game.py calls write(OVR, strref) before it writes dialog.tlk.

Sources (see the OKF concept /rules/character-rules.md): DSUN.EXE (race/class masks, racial modifiers, XP rows and
the race x class x class multi-class grid at file offset 254736, as mined by ref/opends chargen-flow.md) and the DS1
manual (ability requirements, prime requisites, hit dice).

Engine mapping (GemRB has 13 fixed class slots and BG2 class IDs 1..21):
  preserver = MAGE (1), gladiator = a FIGHTER kit (DS1 never multi-classes gladiators), psionicist = the spare
  CLASS13 slot (ID 22, the one ID the engine's levelslotsbg maps to it). BG2's combo IDs are kept where the
  combo exists; new combos get IDs 23 and up. clskills.2da row i is class ID i (HasPlayerClass: ID < its rows).
"""
import itertools, os, struct, sys
from gff import game_file

STATS = ['STR', 'DEX', 'CON', 'INT', 'WIS', 'CHR']

# DS1 creation class order (exe enum 1..8) -> our key
DS_ORDER = ['cleric', 'druid', 'fighter', 'gladiator', 'preserver', 'psionicist', 'ranger', 'thief']

# key: engine row name, ID, display name, hp table, save table, MC_WAS flag, BG2 item-usability bit,
#      manual ability minimums, prime requisites, XP to reach levels 2..20 (exe row x100; the
#      dips (ranger levels 16-17, psionicist 18-19) fixed to the 3000 step, as DS2 fixed the ranger row)
_X = lambda *v: [x * 100 for x in v]
BASE = {
    'preserver': dict(row='MAGE', id=1, name='Preserver', hp='HPWIZ', save='SAVEWIZ', mcwas=0x10, use=0x40000,
                      req={'INT': 9}, prime=['INT'],
                      xp=_X(25, 50, 100, 200, 400, 600, 900, 1350, 2500, 3750, 7500, 11250, 15000, 18750, 22500,
                            26250, 30000, 33750, 37500)),
    'fighter':   dict(row='FIGHTER', id=2, name='Fighter', hp='HPWAR', save='SAVEWAR', mcwas=0x08, use=0x800,
                      req={'STR': 9}, prime=['STR'],
                      xp=_X(20, 40, 80, 160, 320, 640, 1250, 2500, 5000, 7500, 10000, 12500, 15000, 17500, 20000,
                            22500, 25000, 27500, 30000)),
    'cleric':    dict(row='CLERIC', id=3, name='Cleric', hp='HPPRS', save='SAVEPRS', mcwas=0x20, use=0x80,
                      req={'WIS': 9}, prime=['WIS'],
                      xp=_X(15, 30, 60, 130, 275, 550, 1100, 2250, 4500, 6750, 9000, 11250, 13500, 15750, 18000,
                            20250, 22500, 24750, 27000)),
    'thief':     dict(row='THIEF', id=4, name='Thief', hp='HPROG', save='SAVEROG', mcwas=0x40, use=0x400000,
                      req={'DEX': 9}, prime=['DEX'],
                      xp=_X(12, 25, 50, 100, 200, 400, 700, 1100, 1600, 2200, 4400, 6600, 8800, 11000, 13200,
                            15400, 17600, 19800, 22000)),
    'druid':     dict(row='DRUID', id=11, name='Druid', hp='HPPRS', save='SAVEPRS', mcwas=0x80, use=0x40000000,
                      req={'WIS': 12, 'CHR': 15}, prime=['WIS', 'CHR'],
                      xp=_X(20, 40, 75, 125, 200, 350, 600, 900, 1250, 6750, 9000, 11250, 13500, 15750, 18000,
                            20250, 22500, 24750, 27000)),
    'ranger':    dict(row='RANGER', id=12, name='Ranger', hp='HPWAR', save='SAVEWAR', mcwas=0x100, use=0x200000,
                      req={'STR': 13, 'DEX': 13, 'CON': 14, 'WIS': 14}, prime=['STR', 'DEX', 'WIS'],
                      xp=_X(22, 45, 90, 180, 360, 750, 1500, 3000, 6000, 9000, 12000, 15000, 18000, 21000, 24000,
                            27000, 30000, 33000, 36000)),
    'psionicist': dict(row='CLASS13', id=22, name='Psionicist', hp='HPPSI', save='SAVEROG', mcwas=0, use=0x40,
                       req={'CON': 11, 'INT': 12, 'WIS': 15}, prime=['CON', 'WIS'],
                       xp=_X(22, 44, 88, 165, 300, 550, 1000, 2000, 4000, 6000, 8000, 10000, 12000, 15000, 18000,
                             21000, 24000, 27000, 30000)),
}
GLADIATOR = dict(row='GLADIATOR', kit=0x40000, name='Gladiator', req={'STR': 13, 'DEX': 12, 'CON': 15},
                 prime=['STR'])

# BG2 combo IDs; any other combo gets the next free ID from 23 (in COMBO_ORDER order)
BG2_COMBO = {('fighter', 'preserver'): 7, ('cleric', 'fighter'): 8, ('fighter', 'thief'): 9,
             ('fighter', 'preserver', 'thief'): 10, ('preserver', 'thief'): 13, ('cleric', 'preserver'): 14,
             ('cleric', 'thief'): 15, ('druid', 'fighter'): 16, ('cleric', 'fighter', 'preserver'): 17,
             ('cleric', 'ranger'): 18}
BG2_COMBO_USE = {7: 0x2000, 8: 0x4000, 9: 0x20000, 10: 0x10000, 13: 0x80000, 14: 0x100, 15: 0x200, 16: 0x1000,
                 17: 0x8000, 18: 0x400}
# ITM +0x1E usability bitmask for non-BG2 multi-class combos (unused BG2 Paladin/Monk bits) and preserver-only items
# (ds1-scroll-preserver-only): every class without a preserver member has a bit set in PRESERVER_ONLY_USE.
DS_COMBO_USE_OTHER, DS_COMBO_USE_PRESERVER = 0x100000, 0x20000000
PRESERVER_ONLY_USE = (
    sum(b['use'] for k, b in BASE.items() if k != 'preserver')
    | sum(BG2_COMBO_USE[cid] for combo, cid in BG2_COMBO.items() if 'preserver' not in combo)
    | DS_COMBO_USE_OTHER
)
# row-name order = level-stat order (IE_LEVEL, IE_LEVEL2, IE_LEVEL3): BG2's names, else warrior, priest, mage,
# thief, psionicist
NAME_ORDER = ['ranger', 'fighter', 'cleric', 'druid', 'preserver', 'thief', 'psionicist']
BG2_NAMES = {7: 'FIGHTER_MAGE', 8: 'FIGHTER_CLERIC', 9: 'FIGHTER_THIEF', 10: 'FIGHTER_MAGE_THIEF',
             13: 'MAGE_THIEF', 14: 'CLERIC_MAGE', 15: 'CLERIC_THIEF', 16: 'FIGHTER_DRUID',
             17: 'FIGHTER_MAGE_CLERIC', 18: 'CLERIC_RANGER'}

# races: key, row name, ID (BG2 IDs kept for the shared races), name, DS1 exe race index, BG2 usability bit,
#        racial modifiers STR DEX CON INT WIS CHA (exe), sexes allowed, can dual-class
RACES = [
    ('human',      'HUMAN',      1, 'Human',      1, 0x8000000,  (0, 0, 0, 0, 0, 0),    'MF', 1),
    ('elf',        'ELF',        2, 'Elf',        3, 0x800000,   (0, 2, -2, 1, -1, 0),  'MF', 0),
    ('half-elf',   'HALF_ELF',   3, 'Half-Elf',   4, 0x2000000,  (0, 1, -1, 0, 0, 0),   'MF', 0),
    ('dwarf',      'DWARF',      4, 'Dwarf',      2, 0x1000000,  (1, -1, 2, 0, 0, -2),  'MF', 0),
    ('halfling',   'HALFLING',   5, 'Halfling',   6, 0x4000000,  (-2, 2, -1, 0, 2, -1), 'MF', 0),
    ('half-giant', 'HALF_GIANT', 6, 'Half-Giant', 5, 0x10000000, (4, -5, 2, -5, -3, -3), 'MF', 0),
    ('mul',        'MUL',        7, 'Mul',        7, 0x80000000, (2, 0, 1, -1, 0, -2),  'M', 0),
    ('thri-kreen', 'THRI_KREEN', 8, 'Thri-Kreen', 8, 0,          (0, 2, 0, -1, 1, -2),  'F', 0),
]
RACE_MASK = {1: 0xFF, 2: 0xB5, 3: 0xBF, 4: 0xFF, 5: 0xB6, 6: 0xF7, 7: 0xF5, 8: 0xF6}   # exe, bit 0x80 >> (c-1)
GRID_OFFSET, GRID_SIZE = 254736, 576                  # DSUN.EXE race x classA x classB grid
# pre-adjustment roll range (DS1: best of 4 x 4d4+4); the GUI adds the racial modifier (BG2 GUICG4 math)
ROLL_MIN, ROLL_MAX = 8, 20
# DS1 caps at level 9 (exe 0x87be6: cmp byte es:[bx+24h], 9; jl, in the level-up check after the XP-threshold
# compare; user decision 2026-11-26). DS2 caps at 15: the same check at DS2 exe 0x959a5 (cmp byte es:[bx+1Eh],
# 0Fh; jb; DS2's PC class slot is 0x42 bytes with the level at +1Eh, DS1's 0x47 with it at +24h), and the XP
# award skips a level-15 slot (0x6fb51, cmp ..., 0Fh; je). The XP rows keep all 20 levels, so tables() takes
# the cap; write() picks it from the exe (level_cap). LEVEL_CAP stays DS1's: save_value's DS1 rule ends there.
LEVEL_CAP = 9
DS2_LEVEL_CAP = 15
# DS2 creation (ds2-chargen-levels): a new character starts at level 7 single-class, 6 in each class multi-class
# (characters created in DS2's own chargen, and its shipped roster, CHARSAVE.GFF CHAR 34-43 +30..32). DS2's XP does
# not follow an even split (Zontorra ranger/thief 6/6 at 36000), so the levels are a clskills.2da column (STARTLEV,
# DSCharGenRules.GetStartingXPAndLevels); 0 (DS1) = derive them from STARTXP as before.
DS2_START_LEVELS = (7, 6)

# weapon proficiencies (BG2 model, user decision 2026-11-26): one per DS weapon item type (tools/items.py
# PROF_STAT); weapprof.2da ID = the proficiency stat. Preservers keep the 2e wizard weapon list.
WEAPON_PROFS = [   # row, stat, name, description, preserver may use
    ('LONG_SWORD', 90, 'Long Sword', 'Long blades: swords, the draketooth and other great blades.', 0),
    ('SHORT_SWORD', 91, 'Short Sword', 'Short blades.', 0),
    ('AXE', 92, 'Axe', 'Axes, from hand axes to the great axe, and picks.', 0),
    ('DAGGER', 96, 'Dagger', 'Daggers and knives.', 1),
    ('SPEAR', 98, 'Spear', 'Spears.', 0),
    ('POLEARM', 99, 'Polearm', 'Polearms: the gythka, the cahulak and their kin.', 0),
    ('BLUNT', 101, 'Blunt Weapons', 'Maces, clubs and hammers.', 0),
    ('QUARTERSTAFF', 102, 'Quarterstaff', 'The staff.', 1),
    ('CROSSBOW', 103, 'Crossbow', 'Crossbows.', 0),
    ('BOW', 104, 'Bow', 'Bows.', 0),
    ('THROWN', 106, 'Thrown Weapons', 'Darts, javelins, nets and the chatkcha.', 1),
    ('SLING', 107, 'Sling', 'Slings.', 1),
]
# 2e PHB slots: initial, levels per new slot, star cap (weapprof.2da class columns: fighters may specialise and
# beyond, rangers 2, others 1; at level 1 at most 2, profsmax.2da). Penalties are clskills NO_PROF.
PROF_SLOTS = {'fighter': (4, 3, 5), 'ranger': (4, 3, 2), 'cleric': (2, 4, 1), 'druid': (2, 4, 1),
              'thief': (2, 4, 1), 'psionicist': (2, 5, 1), 'preserver': (1, 6, 1)}
# BG2-style lore (task party-lore-rule): per-level class rate (lore.2da, read by LUCommon.SetupLore) and INT/WIS
# ability bonus (lorebon.2da, read by Interface::ReadAbilityTable and added twice in Actor::RefreshPCStats).
LORE_RATE = {'preserver': 3, 'thief': 3, 'psionicist': 3, 'fighter': 1, 'cleric': 1, 'druid': 1, 'ranger': 1}
LORE_BON = [-20] * 7 + [-10] * 3 + [0] * 5 + [3, 5, 7, 10, 12, 15, 20, 25, 30, 35, 40]
# wspecial.2da rows = stars: to-hit, damage, speed (BG2-style); wspatck.2da extra attacks (-1 = +1/2) by stars x
# warrior level: 3/2 at 7 (2e PHB), a specialist one step ahead
WSPECIAL = [(0, 0, 0), (0, 0, 0), (1, 2, 0), (2, 2, 0), (2, 3, 0), (3, 4, 0)]
WSPATCK = lambda stars, lv: 0 if stars == 0 else (-1 if lv >= 7 else 0) if stars == 1 else (1 if lv >= 7 else -1)

# gladiator kit abilities (kitlist ABILITIES -> CLABGLAD.2DA, applied by GUICommon.AddClassAbilities at chargen and
# level-up): level 1 = 1 star in every weapon (2e: proficient with all weapons, so never the NO_PROF penalty;
# opcode 233 only raises a stat), level 5 = AC -1 (DS1: the gladiator AC bonus, -1 at level 5, also without
# armor; 2e gives 1 per 5 levels, so with the level-9 cap only level 5). DS1 has no unarmed bonus for gladiators.
GLAD_ABILITIES = [('DSGLADPF', 1, [(233, 1, stat) for _r, stat, *_x in WEAPON_PROFS]),
                  ('DSGLADAC', 5, [(0, 1, 0)])]

# ARENA_BOUT (REQUEST 14, DSUN.EXE) sets Celgor's Dexterity to 25 and his AC to -9 for the bout: opcode 15 type 1
# (set DEX), opcode 0 type 16 (natural AC, lowered to -9). translate.actions.arena_bout applies it (ApplySpellRES).
# DS shows the arena from the pen (the view centres on Celgor); in GemRB only explorers lift the fog
# (Map::UpdateFog), so opcode 268 (ExploreModifier) makes Celgor one: the party can watch the bout.
BOUT_CELGOR_SPL, BOUT_CELGOR_FX = 'DSCELGOR', [(15, 25, 1), (0, -9, 16), (268, 1, 1)]


def spl(effects, target=1, timing=1):
    """A minimal SPL V1: one extended header (innate, self) whose feature blocks are `effects` [(opcode, param1,
    param2)], each permanent (`timing` 1, or 9 = permanent after death for passive kit abilities so opcode 0
    modifies Generic AC once instead of mutating Base AC) on the caster (feature target 1), or with `target` 2 on
    the preset target: a script's ApplySpellRES casts as its Sender, so target 1 would hit the speaker, not the
    creature named. An effect's 4th element is its resource. GemRB.ApplySpell applies them (Interface::ApplySpell)."""
    import struct
    hdr = bytearray(0x72)
    hdr[0:8] = b'SPL V1  '
    struct.pack_into('<ii', hdr, 0x08, -1, -1)
    struct.pack_into('<H', hdr, 0x1c, 4)                       # innate
    struct.pack_into('<ii', hdr, 0x50, -1, -1)
    struct.pack_into('<IHIHH', hdr, 0x64, 0x72, 1, 0x72 + 0x28, 0, 0)
    ext = bytearray(0x28)
    ext[0], ext[0x0c] = 1, 5                                  # standard form, target caster
    struct.pack_into('<HH', ext, 0x02, 4, 0)                  # location innate, range 0
    struct.pack_into('<H', ext, 0x10, 1)                      # level required
    struct.pack_into('<HH', ext, 0x1e, len(effects), 0)
    feats = b''.join(struct.pack('<HBBiiBBIBB8siiii4x', op, target, 0, p1, p2, timing, 2, 0, 100, 0, b''.join(res), 0, 0, 0, 0)
                     for op, p1, p2, *res in effects)
    return bytes(hdr + ext) + feats

# thief skills (BG2 skills.2da layout; BG2 points: 40 at level 1, 25 per level). DS1 has no detect illusion or
# set traps. skilldex = DS Campaign Setting Table XXI (p35; 9..24, below 9 as 9, 25 as 24); skillrac = Table XX
# (p35). Half-giants and thri-kreen may not be thieves (Table V, p8; the exe agrees): their rows stay 0.
# See .okf/reference/2e-dark-sun/thief-skills.md
THIEF_SKILLS = [('PICK_POCKETS', 29, 'Pick Pockets', 'Lifting purses and small items unseen.'),
                ('OPEN_LOCKS', 26, 'Open Locks', 'Picking locks.'),
                ('FIND_TRAPS', 28, 'Find/Remove Traps', 'Finding and disarming traps.'),
                ('MOVE_SILENTLY', 27, 'Move Silently', 'Moving without being heard.'),
                ('HIDE_IN_SHADOWS', 135, 'Hide in Shadows', 'Hiding in shadow, unseen.')]
SKILL_POINTS = (40, 25)
SKILL_DEX = {9: (-15, -10, -10, -20, -10), 10: (-10, -5, -10, -15, -5), 11: (-5, 0, -5, -10, 0),
             12: (0, 0, 0, -5, 0), 16: (0, 5, 0, 0, 0), 17: (5, 10, 0, 5, 5), 18: (10, 15, 5, 10, 10),
             19: (15, 20, 10, 15, 15), 20: (20, 25, 12, 20, 17), 21: (25, 27, 15, 25, 20),
             22: (27, 30, 17, 30, 22), 23: (30, 33, 20, 33, 24), 24: (33, 35, 22, 35, 27)}
SKILL_RACE = {'DWARF': (0, 10, 15, 0, 0), 'ELF': (5, -5, 0, 5, 10), 'HALF_ELF': (10, 0, 0, 0, 5),
              'HALFLING': (5, 5, 5, 10, 15), 'MUL': (0, -5, 0, 5, 0)}


def skill_dex(dex):
    return SKILL_DEX.get(max(9, min(dex, 24)), (0,) * 5)

DESC = {
    'Fighter': 'Fighter: a trained soldier, skilled with every weapon and armour. Prime requisite: Strength.',
    'Gladiator': 'Gladiator: an arena-trained slave warrior, the deadliest unarmed and armed fighter of Athas. '
                 'Requires Strength 13, Dexterity 12, Constitution 15.',
    'Ranger': 'Ranger: a hunter and survivalist of the wastes who gains priest spells at higher levels. '
              'Requires Strength 13, Dexterity 13, Constitution 14, Wisdom 14.',
    'Preserver': 'Preserver: a wizard who draws magic without harming the land. Cannot wear armour. '
                 'Prime requisite: Intelligence.',
    'Cleric': 'Cleric: a priest of one elemental sphere. Prime requisite: Wisdom.',
    'Druid': 'Druid: a priest who guards a place of the land and draws power from it. Cannot wear armour. '
             'Requires Wisdom 12, Charisma 15.',
    'Thief': 'Thief: a stealthy expert in locks, traps and backstabbing. Prime requisite: Dexterity.',
    'Psionicist': 'Psionicist: a master of the powers of the mind. Requires Constitution 11, Intelligence 12, '
                  'Wisdom 15.',
}
RACE_DESC = {
    'Human': 'Humans can be of any class and are the only race that can dual-class.',
    'Elf': 'Athasian elves are tall desert runners, quick and clever but frail.',
    'Half-Elf': 'Half-elves are self-reliant wanderers accepted by neither parent race.',
    'Dwarf': 'Athasian dwarves are short, hairless and immensely strong and tough.',
    'Halfling': 'Halflings are small, agile jungle folk with keen senses.',
    'Half-Giant': 'Half-giants are huge and enormously strong, but slow-witted.',
    'Mul': 'Muls, the sterile offspring of humans and dwarves, are tireless and always male.',
    'Thri-Kreen': 'Thri-kreen are insectoid hunters with a hard shell; they cannot wear armour and are always female.',
}

# alignments (BG2 aligns.2da / alignmnt.2da layout; itemuse.2da reads VALUE col 3 and USABILITY col 5).
# DS1 (DSUN.EXE, screen-flow 8.2) forces druids to True Neutral and allows all 9 alignments for other classes.
ALIGNS = [   # row, name, value, colname, usability, desc
    ('LAWFUL_GOOD',     'Lawful Good',     '0x11', 'L_G', '0x14', 'Honourable, compassionate and bound by duty and law.'),
    ('NEUTRAL_GOOD',    'Neutral Good',    '0x21', 'N_G', '0x24', 'Devoted to doing good without bias toward law or chaos.'),
    ('CHAOTIC_GOOD',    'Chaotic Good',    '0x31', 'C_G', '0x05', 'Kind-hearted rebel who values freedom and conscience over law.'),
    ('LAWFUL_NEUTRAL',  'Lawful Neutral',  '0x12', 'L_N', '0x18', 'Guided by order, tradition or a personal code above good or evil.'),
    ('TRUE_NEUTRAL',    'True Neutral',    '0x22', 'N_N', '0x28', 'Seeks balance in all things; the natural alignment of druids.'),
    ('CHAOTIC_NEUTRAL', 'Chaotic Neutral', '0x32', 'C_N', '0x09', 'Follows whim and survival above all rules or causes.'),
    ('LAWFUL_EVIL',     'Lawful Evil',     '0x13', 'L_E', '0x12', 'Methodical, ruthless and willing to use law and hierarchy for power.'),
    ('NEUTRAL_EVIL',    'Neutral Evil',    '0x23', 'N_E', '0x22', 'Self-serving and merciless, doing whatever it takes to prosper.'),
    ('CHAOTIC_EVIL',    'Chaotic Evil',    '0x33', 'C_E', '0x03', 'Cruel, destructive and answerable to no authority.'),
]
ALIGN_COLS = ['L_G', 'L_N', 'L_E', 'N_G', 'N_N', 'N_E', 'C_G', 'C_N', 'C_E']


# DS2 (ds2-ui-art-rules, 2026-12-03): its DSUN.EXE holds the same race masks (file 0x43880) and the same STR
# tables at DS1's offsets + DS2_STR_SHIFT, but not the grid: that is RESOURCE.GFF DATA 1001 beside it, the
# same 576 bytes as DS1's. A DS2 install is one with OBJEX.GFF beside DSUN.EXE (as region.Game).
DS2_GRID_DATA, DS2_STR_SHIFT = 1001, 0x4710


def _is_ds2(exe_path):
    return os.path.exists(game_file(os.path.dirname(exe_path), 'OBJEX.GFF'))


def read_grid(exe_path):
    if _is_ds2(exe_path):
        from gff import GFF
        grid = GFF(game_file(os.path.dirname(exe_path), 'RESOURCE.GFF')).get('DATA', DS2_GRID_DATA)
        assert len(grid) == GRID_SIZE, ('not the DS2 grid', len(grid))
        return grid
    exe = open(exe_path, 'rb').read()
    return exe[GRID_OFFSET:GRID_OFFSET + GRID_SIZE]


# Strength (strmod.2da, rows = STR 0..25, read by row position): to-hit and damage are DSUN.EXE's own
# 26-byte tables (DGROUP 0x7c2 / 0x7a8, file 0x49122 / 0x49108; ref rules-tables.md section 4), which
# match the 2e PHB and go on to STR 25 (+7 hit, +14 damage). Bend bars (%) are the PHB Table 1 column
# (the exe has no such table). DS1 has no exceptional (18/xx) Strength (classes.2da STREXTRA 0), so
# strmodex.2da is all zeros.
# Weight allowance (lb): DSUN.EXE's STR carry table (DGROUP 0x740, file 0x490a0; 26 rows of two words in
# tenths of a pound: PHB weight allowance and max press, but STR 18 is 185/330 lb). Its only live use is the
# item-move check in module 24 (file 0x6f28e): an item that would take a PC's load above the max press is
# refused with "Too heavy a load to carry". The linear slowdown from allowance to max press (module 10, file
# 0x5e8fb) has no caller, so DS1 never slows a loaded PC. GemRB halves speed above WEIGHT_ALLOWANCE and stops
# the PC above twice it, so WEIGHT_ALLOWANCE = max press: full speed for every load DS1 lets a PC carry.
STR_DAMAGE_OFFSET, STR_HIT_OFFSET, STR_CARRY_OFFSET = 0x49108, 0x49122, 0x490a0
# Dexterity (dexmod.2da, rows = DEX 0..25): DSUN.EXE's 26-byte missile/reaction and AC tables (DGROUP 0x7dc /
# 0x7f6 DS1, 0x84c / 0x866 DS2; ref rules-tables.md section 4, combat-flow.md section 4).
DEX_MISSILE_OFFSET, DEX_AC_OFFSET = 0x4913c, 0x49156
STR_BEND_BARS = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 4, 4, 7, 7, 10, 13, 16, 50, 60, 70, 80, 90, 95, 99]


def level_cap(exe_path):
    return DS2_LEVEL_CAP if _is_ds2(exe_path) else LEVEL_CAP


def str_tables(exe_path):
    exe = open(exe_path, 'rb').read()
    shift = DS2_STR_SHIFT if _is_ds2(exe_path) else 0
    sb = lambda off: [b - 256 if b > 127 else b for b in exe[off + shift:off + shift + 26]]
    hit, dmg = sb(STR_HIT_OFFSET), sb(STR_DAMAGE_OFFSET)
    assert hit[18] == 2 and dmg[18] == 4 and hit[25] == 7 and dmg[25] == 14, ('not the DS1 STR tables', hit, dmg)
    carry = struct.unpack_from('<52h', exe, STR_CARRY_OFFSET + shift)
    press = [carry[2 * i + 1] // 10 for i in range(26)]
    assert carry[20:22] == (400, 1150) and press[18] == 330 and press[25] == 1750, ('not the DS1 carry table', carry)
    mis, ac = sb(DEX_MISSILE_OFFSET), sb(DEX_AC_OFFSET)
    assert mis[18] == 2 and ac[18] == -4 and mis[25] == 5 and ac[25] == -6, ('not the DS1 DEX tables', mis, ac)
    cols = ['TO_HIT', 'DAMAGE', 'BEND_BARS_LIFT_GATES', 'WEIGHT_ALLOWANCE']
    return {'STRMOD.2DA': _table(cols, [(str(i), [hit[i], dmg[i], STR_BEND_BARS[i], press[i]])
                                        for i in range(26)], '0'),
            'STRMODEX.2DA': _table(cols, [(str(i), [0, 0, 0, 0]) for i in range(101)], '0'),
            'DEXMOD.2DA': _table(['REACTION', 'MISSILE', 'AC'], [(str(i), [mis[i], mis[i], ac[i]])
                                                                 for i in range(26)], '0')}


def legal_sets(grid, ds_race):
    """The DS1 class sets a race may start with: singles from the race mask, multis from the grid."""
    bit = lambda c: 0x80 >> c
    sets = {frozenset([DS_ORDER[c]]) for c in range(8) if RACE_MASK[ds_race] & bit(c)}
    g = lambda a, b: grid[(ds_race - 1) * 72 + a * 9 + b]
    for a in range(8):
        for b in range(8):
            if g(a, 0) & bit(b):
                sets.add(frozenset([DS_ORDER[a], DS_ORDER[b]]))
                for c in range(8):
                    if g(a, b + 1) & bit(c):
                        sets.add(frozenset([DS_ORDER[a], DS_ORDER[b], DS_ORDER[c]]))
    return sets


def _engine_key(k):
    return 'fighter' if k == 'gladiator' else k


def build_model(grid):
    """-> (classes, race_sets): classes is an ordered list of dicts (base classes first, then combos by ID)."""
    race_sets = {}
    combos = set()
    for key, _row, _id, _n, ds_race, *_ in RACES:
        s = legal_sets(grid, ds_race)
        race_sets[key] = s
        combos |= {tuple(sorted(x)) for x in s if len(x) > 1}
    # humans dual-class into any pair (exe: then ANY class); a gladiator duals as a fighter kit
    pairs = itertools.combinations(sorted(k for k in BASE), 2)
    duals = {p for p in pairs}
    combos |= duals
    for c in combos:
        assert 'gladiator' not in c, c
    classes = []
    for key, b in sorted(BASE.items(), key=lambda kv: kv[1]['id']):
        classes.append(dict(key=key, members=(key,), row=b['row'], id=b['id'], multi=0, **{
            k: b[k] for k in ('name', 'hp', 'save', 'mcwas', 'use', 'req', 'prime', 'xp')}))
    next_id = 23
    for combo in sorted(combos, key=lambda c: (BG2_COMBO.get(c, 99), len(c), c)):
        cid = BG2_COMBO.get(combo)
        if cid is None:
            cid, next_id = next_id, next_id + 1
        order = sorted(combo, key=NAME_ORDER.index)
        row = BG2_NAMES.get(cid) or '_'.join(BASE[k]['row'] for k in order)
        name = '/'.join(BASE[k]['name'] for k in order)
        req = {}
        for k in combo:
            for s, v in BASE[k]['req'].items():
                req[s] = max(req.get(s, 0), v)
        multi = sum(1 << (BASE[k]['id'] - 1) for k in combo)
        hp = BASE[order[0]]['hp']
        classes.append(dict(key='/'.join(order), members=tuple(order), row=row, id=cid, multi=multi, name=name,
                            hp=hp, save=BASE[order[0]]['save'], mcwas=0,
                            use=BG2_COMBO_USE.get(cid, DS_COMBO_USE_PRESERVER if 'preserver' in combo else DS_COMBO_USE_OTHER),
                            req=req, prime=[], xp=None))
    classes.sort(key=lambda c: c['id'])
    return classes, race_sets


def race_allows(race_sets, race_key, members):
    ms = set('gladiator' if m == 'gladiator' else m for m in members)
    return frozenset(ms) in race_sets[race_key]


def _table(cols, rows, default='*'):
    """rows: [(name, [values])] -> 2DA text; column widths padded for reading."""
    w0 = max([len(r[0]) for r in rows] + [4]) + 2
    ws = [max([len(str(c))] + [len(str(r[1][i])) for r in rows]) + 2 for i, c in enumerate(cols)]
    out = ['2DA V1.0', default, ' ' * w0 + ''.join(str(c).ljust(w) for c, w in zip(cols, ws)).rstrip()]
    for name, vals in rows:
        out.append(name.ljust(w0) + ''.join(str(v).ljust(w) for v, w in zip(vals, ws)).rstrip())
    return '\n'.join(out) + '\n'


def _ids(pairs):
    return 'IDS V1.0\n' + ''.join(f'{v} {n}\n' for v, n in pairs)


def start_xp(c, start_levels=None):
    """DS1 creation: a single class starts at level 3; a multi at 2 per class with the shared pool
    max(level-2 XP) per class (classes that reach 3 on it get 3).
    DS2 (start_levels = (single, multi)): a single class gets its level-7 threshold; a multi the pool that puts
    every share at its level-6 threshold, but below the cheapest member's level 7 (so no class can level up at
    once; with preserver/thief the preserver share sits below its level-6 threshold, as DS2's roster XP does)."""
    if start_levels:
        single, multi = start_levels
        if not c['multi']:
            return c['xp'][single - 2]
        n = len(c['members'])
        return n * min(max(BASE[k]['xp'][multi - 2] for k in c['members']),
                       min(BASE[k]['xp'][multi - 1] for k in c['members']) - 1)
    if not c['multi']:
        return c['xp'][1]
    return len(c['members']) * max(BASE[k]['xp'][0] for k in c['members'])


def hp_table(sides, dice_to, bonus):
    rows = []
    for lv in range(1, 21):
        rows.append((str(lv), [sides, 1, 0] if lv <= dice_to else [0, 0, bonus]))
    return _table(['SIDES', 'ROLLS', 'MODIFIER'], rows, '0')


# Saving throws, DS1 exe rules block +0x6c (opends rules-tables.md 1): per group and category (death, wands, poly,
# breath, spell = the stat order) save = base - min(step*(level-1)//100, cap). Above level 9 the 2e PHB band
# value where it is better (DS2's levels; DS1 stops at 9).
SAVE_RULE = {
    'SAVEPRS': [(10, 45, 2), (14, 45, 6), (13, 45, 5), (16, 45, 8), (15, 45, 7)],
    'SAVEWAR': [(14, 69, 3), (16, 69, 5), (15, 69, 4), (17, 82, 4), (17, 69, 6)],
    'SAVEWIZ': [(14, 30, 8), (11, 40, 3), (13, 40, 5), (15, 40, 7), (12, 40, 4)],
    'SAVEROG': [(13, 25, 8), (14, 50, 4), (12, 25, 7), (16, 25, 11), (15, 50, 5)],
}
# PHB bands: (last level of the band, five saves)
SAVE_PHB = {
    'SAVEPRS': [(3, (10, 14, 13, 16, 15)), (6, (9, 13, 12, 15, 14)), (9, (7, 11, 10, 13, 12)),
                (12, (6, 10, 9, 12, 11)), (15, (5, 9, 8, 11, 10)), (18, (4, 8, 7, 10, 9)), (99, (2, 6, 5, 8, 7))],
    'SAVEWAR': [(2, (14, 16, 15, 17, 17)), (4, (13, 15, 14, 16, 16)), (6, (11, 13, 12, 13, 14)),
                (8, (10, 12, 11, 12, 13)), (10, (8, 10, 9, 9, 11)), (12, (7, 9, 8, 8, 10)), (14, (5, 7, 6, 5, 8)),
                (16, (4, 6, 5, 4, 7)), (99, (3, 5, 4, 4, 6))],
    'SAVEWIZ': [(5, (14, 11, 13, 15, 12)), (10, (13, 9, 11, 13, 10)), (15, (11, 7, 9, 11, 8)),
                (20, (10, 5, 7, 9, 6)), (99, (8, 3, 5, 7, 4))],
    'SAVEROG': [(4, (13, 14, 12, 16, 15)), (8, (12, 12, 11, 15, 13)), (12, (11, 10, 10, 14, 11)),
                (16, (10, 8, 9, 13, 9)), (20, (9, 6, 8, 12, 7)), (99, (8, 4, 7, 11, 5))],
}
# THAC0 = 20 - rate*(level-1)//12 (rules block +0x00), best member class wins; psionicists use the rogue rate (2e DS)
THAC0_RATE = {'SAVEPRS': 8, 'SAVEWAR': 12, 'SAVEWIZ': 4, 'SAVEROG': 6}
# 2e PHB spell progressions (the DS1 manual's preserver and cleric tables match them to level 9)
MXSPLWIZ = ['1', '2', '2 1', '3 2', '4 2 1', '4 2 2', '4 3 2 1', '4 3 3 2', '4 3 3 2 1', '4 4 3 2 2',
            '4 4 4 3 3', '4 4 4 4 4 1', '5 5 5 4 4 2', '5 5 5 4 4 2 1', '5 5 5 5 5 2 1', '5 5 5 5 5 3 2 1',
            '5 5 5 5 5 3 3 2', '5 5 5 5 5 3 3 2 1', '5 5 5 5 5 3 3 3 1', '5 5 5 5 5 4 3 3 2']
MXSPLPRS = ['1', '2', '2 1', '3 2', '3 3 1', '3 3 2', '3 3 2 1', '3 3 3 2', '4 4 3 2 1', '4 4 3 3 2',
            '5 4 4 3 2 1', '6 5 5 3 2 2', '6 6 6 4 2 2', '6 6 6 5 3 2 1', '6 6 6 6 4 2 1', '7 7 7 6 4 3 1',
            '7 7 7 7 5 3 2', '8 8 8 8 6 4 2', '9 9 8 8 6 4 2', '9 9 9 8 7 5 2']
# rangers: priest spells from level 8 (DS1 manual = PHB)
MXSPLRAN = [''] * 7 + ['1', '2', '2 1', '2 2', '2 2 1', '3 2 1', '3 2 2', '3 3 2', '3 3 3', '3 3 3', '3 3 3',
                       '3 3 3', '3 3 3']
# wisdom bonus priest spells, cumulative (PHB), WIS 13..25
MXSPLWIS = ['1', '2', '2 1', '2 2', '2 2 1', '2 2 1 1', '3 2 2 1', '3 3 2 2', '3 3 3 2 1', '3 3 3 3 2',
            '4 3 3 3 2 1', '4 3 3 3 3 2', '4 3 3 3 3 3 1']
# dwarves and muls (exe race 2 and 6): save improvement CON*2//7 (DS1 applies it to the warrior row only)
SAVE_RACES = ('DWARF', 'MUL')

# The party figures (sprites.py, OJFF 300-313) are animations PC_ANIM_BASE + figure (actors.NARRATOR_ANIM = 0x6FFF)
PC_ANIM_BASE = 0x6F00


def pc_figure(ds_race: int, female: bool) -> int:
    """Figure index 0-13 for a DS1 exe race index (RACES column 5: 1 human, 2 dwarf, 3 elf, 4 half-elf,
    5 half-giant, 6 halfling, 7 mul, 8 thri-kreen). Muls have only the male figure, thri-kreen the female."""
    if ds_race == 7:
        return 12
    if ds_race == 8:
        return 13
    return 2 * (ds_race - 1) + (1 if female else 0)


def pc_anim_id(ds_race: int, female: bool) -> int:
    return PC_ANIM_BASE + pc_figure(ds_race, female)


def save_value(table, cat, level):
    base, step, cap = SAVE_RULE[table][cat]
    v = base - min(step * (level - 1) // 100, cap)
    if level > LEVEL_CAP:
        v = min(v, next(s for last, s in SAVE_PHB[table] if level <= last)[cat])
    return v


def spell_table(spec, levels):
    rows = []
    for lv, s in enumerate(spec, 1):
        vals = [int(x) for x in s.split()]
        rows.append((str(lv), vals + [0] * (levels - len(vals))))
    return _table([str(i) for i in range(1, levels + 1)], rows, '0')


def tables(grid, strref, level_cap=LEVEL_CAP, start_levels=None):
    classes, race_sets = build_model(grid)
    by_id = {c['id']: c for c in classes}
    out = {}
    races = RACES
    race_rows = [r[1] for r in races]
    s = lambda text: strref(text)

    # classes.2da: itemuse.2da reads ID from column 5 and USABILITY from column 7
    cols = ['NAME_REF', 'CAP_REF', 'DESC_REF', 'SAVE', 'MULTI', 'ID', 'HP', 'USABILITY'] + race_rows + \
           ['STREXTRA', 'CONBONLVL', 'MC_WAS_ID']
    rows = []
    for c in classes:
        allowed = [int(race_allows(race_sets, r[0], c['members'])) for r in races]
        conbon = 9 if c['members'][0] in ('fighter', 'ranger', 'cleric', 'druid', 'psionicist') else 10
        rows.append((c['row'], [s(c['name']), s(c['name'].upper()), s(DESC.get(c['name'], c['name'])), c['save'],
                                c['multi'], c['id'], c['hp'], f"0x{c['use']:08X}"] + allowed +
                     [0, conbon, c['mcwas']]))
    out['CLASSES.2DA'] = _table(cols, rows, '0')
    # clastext.2da: GemRB after 0.9.5 (badf5175b, f87a91874) reads the class IDs and names from here, not from
    # classes.2da (InitActorTables dereferences it unchecked: a crash without it). Same rows as classes.2da;
    # CLASSID sits at column 5 like classes.2da's ID, so itemuse.2da's MCOL 5 finds the row on both versions
    # (master looks MCOL up in clastext, then reads VCOL from classes). 0.9.5 ignores this table.
    out['CLASTEXT.2DA'] = _table(['LOWER', 'MIXED', 'DESCSTR', 'KITID', 'UNUSED', 'CLASSID'],
                                 [(r, [v[0], v[1], v[2], '*', '*', v[5]]) for r, v in rows], '0')
    # hpclass.2da: GemRB after 0.9.5 (LUCommon.SetupHP) reads each class's HP table from here instead of
    # classes.2da's HP column; without it (unhardcoded/bg2 lacks the DS rows) FinalizePC fails. 0.9.5 ignores it.
    out['HPCLASS.2DA'] = _table(['TABLE'], [(r, [v[6]]) for r, v in rows], '*')

    # clswpbon.2da: GemRB 0.9.6 reads here who gets the warriors' extra attacks (wspatck.2da by level) and the to-hit
    # penalty without proficiency; 0.9.5 had them in its code and in clskills NO_PROF. A row it lacks reads 0.
    warriors = {c['row'] for c in classes if set(c['members']) & {'fighter', 'ranger'}}
    out['CLSWPBON.2DA'] = _table(['GETS_PROF_APR', 'UNARMED_DIVISOR', 'ZERO_SKILL_THAC0'], [
        (c['row'], [int(c['row'] in warriors), 0,
                    2 if c['row'] in warriors else 4 if set(c['members']) == {'preserver'} else 3])
        for c in classes], '0')

    # clskills.2da: row i = class ID i
    ccols = ['DRUIDSPELL', 'CLERICSPELL', 'MAGESPELL', 'STARTXP', 'BARDSKILL', 'THIEFSKILL', 'LAYHANDS',
             'TURNLEVEL', 'BOOKTYPE', 'HATERACE', 'ABILITIES', 'NO_PROF', 'STARTXP2', 'RANGERSKILL', 'SAVEBONUS',
             'SPONCAST', 'STARTLEV']
    unused = ['*', '*', '*', 0, '*', '*', '*', 0, 0, '*', '*', '*', 0, '*', 0, '*', 0]
    crows = [('UNUSED', unused)]
    names_by_id = {}
    for i in range(1, max(by_id) + 1):
        c = by_id.get(i)
        if not c:
            crows.append((f'UNUSED{i}', unused)); continue
        m = set(c['members'])
        warrior = bool(m & {'fighter', 'ranger'})
        noprof = -2 if warrior else (-4 if m == {'preserver'} else -3)
        sx = start_xp(c, start_levels)
        slev = start_levels[bool(c['multi'])] if start_levels else 0
        crows.append((c['row'], [
            'MXSPLDRU' if 'druid' in m else '*',
            'MXSPLPRS' if 'cleric' in m else ('MXSPLRAN' if 'ranger' in m else '*'),
            'MXSPLWIZ' if 'preserver' in m else '*', sx, '*',
            'SKILLS' if 'thief' in m else '*', '*', 1 if 'cleric' in m else 0,
            1 if m & {'cleric', 'druid', 'preserver', 'ranger'} else 0, '*', '*', noprof, sx, '*', 0, '*', slev]))
        names_by_id[i] = c['row']
    out['CLSKILLS.2DA'] = _table(ccols, crows, '*')

    # xplevel.2da: only level_cap columns, so the level-up scripts (LUCommon) stop there; xpcap.2da caps the
    # engine's XP at the cap level's threshold (a multi-class's pool: n x the highest member threshold)
    cap = lambda k: BASE[k]['xp'][level_cap - 2]
    xrows = [(c['row'], [0] + c['xp'][:level_cap - 1]) for c in classes if not c['multi']]
    xrows.insert(xrows.index(next(r for r in xrows if r[0] == 'FIGHTER')) + 1,
                 ('GLADIATOR', [0] + BASE['fighter']['xp'][:level_cap - 1]))
    out['XPLEVEL.2DA'] = _table([str(i) for i in range(1, level_cap + 1)], xrows, '0')
    out['XPCAP.2DA'] = _table(['VALUE'], [(c['row'], [len(c['members']) * max(cap(k) for k in c['members'])])
                                          for c in classes], '-1')

    # hp tables: DS1 dice to level 9 (wizards and rogues to 10 in 2e), then the 2e flat bonus
    out['HPWAR.2DA'] = hp_table(10, 9, 3)
    out['HPPRS.2DA'] = hp_table(8, 9, 2)
    out['HPWIZ.2DA'] = hp_table(4, 10, 1)
    out['HPROG.2DA'] = hp_table(6, 10, 2)
    out['HPPSI.2DA'] = hp_table(6, 9, 2)

    # saves (LUCommon.SetupSavingThrows: row = stat order, column index = level-1), THAC0 (SetupThaco: row = class
    # row name, column = level), spell slots (Spellbook.SetupSpellLevels: row = level, column = spell level)
    lv_cols = [str(i) for i in range(1, 21)]
    for t in SAVE_RULE:
        out[t + '.2DA'] = _table(lv_cols, [(n, [save_value(t, i, lv) for lv in range(1, 21)]) for i, n in
                                           enumerate(['DEATH', 'WANDS', 'POLY', 'BREATH', 'SPELL'])], '0')
    thac0 = lambda c, lv: min(20 - THAC0_RATE[BASE[k]['save']] * (lv - 1) // 12 for k in c['members'])
    out['THAC0.2DA'] = _table(lv_cols, [(c['row'], [thac0(c, lv) for lv in range(1, 21)]) for c in classes], '20')
    out['MXSPLWIZ.2DA'] = spell_table(MXSPLWIZ, 9)
    out['MXSPLPRS.2DA'] = spell_table(MXSPLPRS, 7)
    out['MXSPLDRU.2DA'] = spell_table(MXSPLPRS, 7)
    out['MXSPLRAN.2DA'] = spell_table(MXSPLRAN, 3)
    # intmod.2da (task ds1-scroll-learning-int): DS1 learns a scroll's spell on a click, with no INT roll, level or
    # count limit (manual p14, cluebook p124), so every INT learns (100%), up to level 9, any number per level.
    # GemRB reads learn % (Actor::LearnSpell above Normal), max level (Spellbook.CannotLearnSlotSpell at slider 3+),
    # max per level (always). Maze columns (size, dice; rounds): 2e PHB Maze, turns as 10 rounds; DS1 has no Maze.
    maze = lambda i: (40, 2) if i < 3 else (40, 1) if i < 6 else (4, 5) if i < 9 else (4, 4) if i < 12 else \
        (4, 3) if i < 15 else (4, 2) if i < 18 else (4, 1)
    out['INTMOD.2DA'] = _table(['LEARN_SPELL', 'MAX_SPELL_LEVEL', 'MAX_SPELLS', 'MAZE_SIZE', 'MAZE_DICE'],
                               [(str(i), [100, 9, 99, *maze(i)]) for i in range(26)], '0')
    out['MXSPLWIS.2DA'] = _table([str(i) for i in range(1, 8)],
                                 [(str(13 + i), [int(x) for x in s.split()] + [0] * (7 - len(s.split())))
                                  for i, s in enumerate(MXSPLWIS)], '0')
    out['SAVEDWAR.2DA'] = _table([str(i) for i in range(1, 26)],
                                 [(n, [con * 2 // 7 for con in range(1, 26)])
                                  for n in ['DEATH', 'WANDS', 'POLY', 'BREATH', 'SPELL']], '0')
    # hpconbon.2da: the core reads 5 columns by position (STAT_CON_HP_NORMAL, _WARRIOR, _MIN, _REGEN,
    # FATIGUE), rows = CON from 1 (row 0 copies row 1). DS1 has no additive CON hit points; CON only
    # sets the level-up floor max(roll, floor) (exe rules block +0x38), which LUCommon.SetupHP reads
    # as MIN_ROLL. No CON regeneration or fatigue bonus.
    out['HPCONBON.2DA'] = _table(['OTHER', 'WARRIOR', 'MIN_ROLL', 'REGEN_HP', 'FATIGUE'],
                                 [(str(con), [0, 0, 1 if con < 20 else 2 if con == 20 else 3 if con < 23 else 4,
                                              0, 0]) for con in range(1, 26)], '0')

    # weapon proficiencies: weapprof.2da (rows = proficiencies, ID = stat; one column per class row and the
    # gladiator kit = the class's star cap), profs.2da (slots), profsmax.2da (stars at level 1 / later)
    g = GLADIATOR
    slots = lambda c: [PROF_SLOTS[_engine_key(k)] for k in c['members']]
    prof_rows = [(c['row'], c) for c in classes] + [(g['row'], dict(members=('fighter',)))]
    wcols = ['ID', 'NAME_REF', 'DESC_REF'] + [r for r, _c in prof_rows]
    out['WEAPPROF.2DA'] = _table(wcols, [
        (row, [stat, s(name), s(f'{name}: {desc}')] +
         [max([PROF_SLOTS[_engine_key(k)][2] for k in c['members'] if pres or k != 'preserver'], default=0)
          for _r, c in prof_rows])
        for row, stat, name, desc, pres in WEAPON_PROFS], '0')
    out['PROFS.2DA'] = _table(['FIRST_LEVEL', 'RATE'], [(r, [max(x[0] for x in slots(c)), min(x[1] for x in slots(c))])
                                                        for r, c in prof_rows], '0')
    out['PROFSMAX.2DA'] = _table(['FIRST_LEVEL', 'OTHER_LEVELS'], [
        (r, [min(2, max(x[2] for x in slots(c))), max(x[2] for x in slots(c))]) for r, c in prof_rows], '0')
    out['WSPECIAL.2DA'] = _table(['HIT', 'DAMAGE', 'SPEED'], [(str(i), list(v)) for i, v in enumerate(WSPECIAL)], '0')
    out['WSPATCK.2DA'] = _table([str(i) for i in range(1, level_cap + 1)],
                                [(str(st), [WSPATCK(st, lv) for lv in range(1, level_cap + 1)]) for st in range(6)],
                                '0')

    # thief skills: skills.2da (FIRST_LEVEL/RATE rows, then skills; a column per class row with a thief in it),
    # skilldex.2da (rows = DEX), skillrac.2da (rows = race.ids names); the engine adds both to the skill stats
    thieves = [c['row'] for c in classes if 'thief' in c['members']]
    out['SKILLS.2DA'] = _table(['DESC_REF', 'CAP_REF', 'ID'] + thieves, [
        ('FIRST_LEVEL', ['*', '*', '*'] + [SKILL_POINTS[0]] * len(thieves)),
        ('RATE', ['*', '*', '*'] + [SKILL_POINTS[1]] * len(thieves))] + [
        (row, [s(f'{name}: {desc}'), s(name), stat] + [1] * len(thieves)) for row, stat, name, desc in THIEF_SKILLS],
        '-1')
    sk_cols = [r for r, *_ in THIEF_SKILLS]
    out['SKILLDEX.2DA'] = _table(sk_cols, [(str(d), list(skill_dex(d))) for d in range(26)], '0')
    out['SKILLRAC.2DA'] = _table(sk_cols, [(r[1], list(SKILL_RACE.get(r[1], (0,) * 5))) for r in races], '0')

    # lore (task party-lore-rule): lore.2da (RATE per level, LUCommon.SetupLore) and lorebon.2da (INT/WIS bonus,
    # Actor::RefreshPCStats); overrides the demo's empty lorebon.2da stub
    lrows = [(BASE[k]['row'], [LORE_RATE[k]]) for k in BASE] + [(GLADIATOR['row'], [LORE_RATE['fighter']])]
    out['LORE.2DA'] = _table(['RATE'], lrows, '0')
    out['LOREBON.2DA'] = _table(['VALUE'], [(str(i), [v]) for i, v in enumerate(LORE_BON)], '0')

    # kitlist.2da: row 0 reserved, row 1 the gladiator (a fighter kit; UNUSABLE doubles as the IE_KIT value;
    # PROFICIENCY = its weapprof.2da column)
    out['KITLIST.2DA'] = _table(['ROWNAME', 'LOWER', 'MIXED', 'HELP', 'ABILITIES', 'PROFICIENCY', 'UNUSABLE', 'CLASS'], [
        ('0', ['RESERVE', 0, 0, 0, '*', 0, '0x00000000', 0]),
        ('1', [g['row'], s(g['name']), s(g['name']), s(DESC['Gladiator']), 'CLABGLAD', wcols.index(g['row']),
               f"0x{g['kit']:08X}", BASE['fighter']['id']]),
    ], '*')
    out['CLABGLAD.2DA'] = _table([str(i) for i in range(1, level_cap + 1)], [
        (f'ABILITY{i + 1}', ['AP_' + ref if lv == col else '****' for col in range(1, level_cap + 1)])
        for i, (ref, lv, _fx) in enumerate(GLAD_ABILITIES)], '****')
    for ref, _lv, fx in GLAD_ABILITIES:
        out[ref + '.SPL'] = spl(fx, timing=9)
    out[BOUT_CELGOR_SPL + '.SPL'] = spl(BOUT_CELGOR_FX, target=2)

    # races.2da: column 3 is ID (engine), 4 USABILITY (itemuse.2da), 8 the favoured class (iwd2 only: 0);
    # ANIM_M / ANIM_F: the party figure's animation ID (pc_anim_id), set by DSCharGenRules
    rrows = []
    for i, (key, row, rid, name, dsr, use, mods, sexes, dual) in enumerate(races):
        rrows.append((row, [s(name), s(name.upper()), s(RACE_DESC[name]), rid, f'0x{use:08X}', i + 1,
                            'SAVEDWAR' if row in SAVE_RACES else -1, dual, 0,   # '*' would read as the default 0
                            sexes, pc_anim_id(dsr, False), pc_anim_id(dsr, True)]))
    out['RACES.2DA'] = _table(['NAME_REF', 'CAP_REF', 'DESC_REF', 'ID', 'USABILITY', 'SKILL_COLUMN', 'SAVE',
                               'CANDUAL', 'FAVCLASS', 'SEXES', 'ANIM_M', 'ANIM_F'], rrows, '0')
    # racetext.2da + racedata.2da: GemRB after 0.9.5 splits races.2da in two. The engine reads the race IDs
    # and names from racetext (Actor raceID2Name, TLKImporter <RACE>), HASINFRA from racedata; the common
    # GUIScripts load racetext as CommonTables.Races and racedata as CommonTables.RaceData (SAVE, CANDUAL,
    # USABILITY), so without them a dwarf loses its racial saves and the DS races have no names. racetext keeps
    # every races.2da column (same order) plus master's NAME/DESCSTR/UPPERCASE; 0.9.5 ignores both tables.
    # HASINFRA: the races 0.9.5's shared racefeat.2da gave infravision (0.9.6 dropped that table).
    infra = ('ELF', 'HALF_ELF', 'DWARF')
    out['RACETEXT.2DA'] = _table(['NAME_REF', 'CAP_REF', 'DESC_REF', 'ID', 'USABILITY', 'SKILL_COLUMN', 'SAVE',
                                  'CANDUAL', 'FAVCLASS', 'SEXES', 'ANIM_M', 'ANIM_F', 'NAME', 'DESCSTR',
                                  'UPPERCASE'], [(r, v + [v[0], v[2], v[1]]) for r, v in rrows], '0')
    out['RACEDATA.2DA'] = _table(['USABILITY', 'SAVE', 'CANDUAL', 'HASINFRA'],
                                 [(r, [v[4], v[6], v[7], int(r in infra)]) for r, v in rrows], '0')   # SAVE -1: none ('*' reads as '0')

    # abilities
    out['ABILITY.2DA'] = _table(['NAME_REF', 'DESC_REF', 'CAP_REF', 'STAT_ID'], [
        (n, [s(t.title()), s(t.title()), s(t.upper()), sid]) for n, t, sid in [
            ('STRENGTH', 'strength', 36), ('DEXTERITY', 'dexterity', 40), ('CONSTITUTION', 'constitution', 41),
            ('INTELLIGENCE', 'intelligence', 38), ('WISDOM', 'wisdom', 39), ('CHARISMA', 'charisma', 42)]], '0')
    out['ABRACEAD.2DA'] = _table(['MOD_' + x for x in STATS], [(r[1], list(r[6])) for r in races], '0')
    rq_cols = [f'{m}_{x}' for x in STATS for m in ('MIN', 'MAX')]
    out['ABRACERQ.2DA'] = _table(rq_cols, [(r[1], [ROLL_MIN, ROLL_MAX] * 6) for r in races], '0')
    req_rows = [(c['row'], [c['req'].get(x, 0) for x in STATS]) for c in classes]
    req_rows.insert(2, (g['row'], [g['req'].get(x, 0) for x in STATS]))
    out['ABCLASRQ.2DA'] = _table(['MIN_' + x for x in STATS], req_rows, '0')
    # dual-class gates (exe = AD&D: prime requisites 15 in the old class, 17 in the new)
    singles = [c for c in classes if not c['multi']]
    prime_rows = [(c['row'], c['prime']) for c in singles] + [(g['row'], g['prime'])]
    out['ABDCSCRQ.2DA'] = _table(['MIN_' + x for x in STATS],
                                 [(r, [15 if x in p else 0 for x in STATS]) for r, p in prime_rows], '0')
    out['ABDCDSRQ.2DA'] = _table(['MIN_' + x for x in STATS],
                                 [(r, [17 if x in p else 0 for x in STATS]) for r, p in prime_rows], '0')
    # dualclas.2da: old class row -> new class column. The engine records the old class in IE_MC_FLAGS, which has
    # no psionicist flag, so a psionicist cannot dual away; a kit (gladiator) cannot be the new class.
    dcols = [c['row'] for c in singles]
    drows = []
    for r, _p in prime_rows:
        src = 'psionicist' if r == 'CLASS13' else None
        drows.append((r, [0 if (src or col == r or (r == 'GLADIATOR' and col == 'FIGHTER')) else 1 for col in dcols]))
    out['DUALCLAS.2DA'] = _table(dcols, drows, '0')

    # alignments: aligns.2da (CommonTables.Aligns + itemuse.2da) and alignmnt.2da (class legality)
    out['ALIGNS.2DA'] = _table(['NAME_REF', 'DESC_REF', 'CAP_REF', 'VALUE', 'COLNAME', 'USABILITY'], [
        (row, [s(name), s(desc), s(name.upper()), val, col, use])
        for row, name, val, col, use, desc in ALIGNS], '-1')
    arows = []
    for c in classes:
        druid = 'druid' in c['members']
        arows.append((c['row'], [int(col == 'N_N') if druid else 1 for col in ALIGN_COLS]))
    arows.insert(2, (g['row'], [1] * len(ALIGN_COLS)))
    out['ALIGNMNT.2DA'] = _table(ALIGN_COLS, arows, '0')

    # avprefix.2da: avBase = 0 disables BG2 stat-derived animation lookup so FillPlayerInfo keeps the CRE animation
    out['AVPREFIX.2DA'] = _table(['RESOURCE'], [('0', [0])], '*')

    # itemuse.2da (BG2's: kit, alignment, race, class bits)
    out['ITEMUSE.2DA'] = ('2DA V1.0\n0\n        STAT       FILE     MCOL VCOL WHICH\n'
                          '0       KIT        kitlist  6    6    1\n1       ALIGNMENT  aligns   3    5    0\n'
                          '2       RACE       races    3    4    0\n3       CLASS      classes  5    7    0\n')

    # modal.2da (task thief-stealth-mode): GemRB's shared table carries BG strrefs, garbage in our TLK. STEALTH
    # (MS_STEALTH, DSActionBar's Stealth button) casts the shared SNEAK.SPL and runs the Hide action every round
    # (Actor::TryToHide: d100 against (Hide in Shadows + Move Silently) / 2, lowered by light; fails while an
    # enemy sees the thief). The other modes have no Dark Sun use: no text.
    modal = [('NONE', ['*', '*', 0, 0, 0, 0, 0]),
             ('BARDSONG', ['BARDSONG', 'BattleSong', -1, -1, -1, 1, 1]),
             ('DETECTTRAPS', ['FINDTRAP', 'FindTraps', -1, -1, -1, 0, 0]),
             ('STEALTH', ['SNEAK', 'Hide', s('Hiding in shadows'), s('No longer hidden'), s('Failed to hide in shadows'), 0, 0]),
             ('TURNUNDEAD', ['TURN', 'Turn', -1, -1, -1, 1, 1])]
    out['MODAL.2DA'] = _table(['SPELL', 'ACTION', 'STR_ON', 'STR_OFF', 'STR_FAIL', 'AOESPELL', 'REPEAT_MSG'], modal, '*')

    # ids for scripts (Class(), Race(), LevelInClass(), Kit())
    out['CLASS.IDS'] = _ids([(c['id'], c['row']) for c in classes])
    out['RACE.IDS'] = _ids([(r[2], r[1]) for r in races])
    out['KIT.IDS'] = _ids([(0x4000, 'TRUECLASS'), (g['kit'], g['row'])])
    return out


def write(ovr, strref, exe_path):
    out = tables(read_grid(exe_path), strref, level_cap(exe_path),
                 DS2_START_LEVELS if _is_ds2(exe_path) else None)
    out.update(str_tables(exe_path))
    for name, text in out.items():
        if isinstance(text, bytes):
            open(os.path.join(ovr, name.lower()), 'wb').write(text)
        else:
            open(os.path.join(ovr, name.lower()), 'w', newline='\r\n').write(text)
    return sorted(out)


if __name__ == '__main__':
    # dry run: print the tables with fake strrefs
    seen = {}
    def fake(t):
        return seen.setdefault(t, 100000 + len(seen))
    import paths
    exe = sys.argv[1] if len(sys.argv) > 1 else game_file(paths.DS1_DATA, 'DSUN.EXE')
    for name, text in {**tables(read_grid(exe), fake, level_cap(exe), DS2_START_LEVELS if _is_ds2(exe) else None),
                       **str_tables(exe)}.items():
        if len(sys.argv) > 2 and sys.argv[2].upper() not in name:
            continue
        print('==', name); print(text.hex(' ', 16) if isinstance(text, bytes) else text)
