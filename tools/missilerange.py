"""Missile weapon ranges by the 2e rules (user, 2026-12-25; task ds1-missile-range-cells).

RANGES holds each weapon's short / medium / long range in yards and the book it is from. Dark Sun's own IT1R / 'ALL ' 4
numbers (cells: Bow 17, Sling 16, thrown 9) are not used.

A map cell (48 port px) is FEET_PER_CELL = 4 feet: Dark Sun's area records are quarter feet, in sixteenths of a cell
(spells.AREA). Fireball and Ice Storm (2e: 20-foot radius) are 80, Flame Strike (5-foot radius) 20, Stinking Cloud
(20-foot cube) a radius of 40. So a GemRB range unit (16 px) is 16 inches and a yard is 2.25 units.

GemRB lets nobody shoot farther than the attacker sees (Actor::GetWeaponRange): 28 units, 12 yards. REACH is 2 less:
weapon range counts from edge to edge of the two circles, but AttackCore's CanSee from the attacker's centre, so with
28 an archer 470 px off (two small circles) is in range, does not see the target, and never shoots (measured; scenario
bow_shot_range). A PC's circle is 16 px at most, 1.33 units north-south. Every long range is beyond REACH, so all these weapons
shoot from there.

The rules' -2 to hit at medium range concerns only the weapons whose short range ends below the cap (FAR_TABLE):
blocks() lets the global script note how far each PC's target is, DSMissileRange.py puts the penalty on the PC. The -5
at long range cannot come up: no weapon's medium range ends below the cap. Creatures shoot from
REACH too. DS2's DSCOMBAT applies the -2 for the staff sling and thrown dagger (dscombat.medium_blocks).
"""
import os
import areaproj

PHB, CFH, TKA = "Player's Handbook, Table 45", "Complete Fighter's Handbook", 'Thri-Kreen of Athas, Table 3.2'
# (lower-case) fragment of the base name -> (short, medium, long) yards, book; the first match wins.
# The Bow is a longbow with sheaf arrows by its weight and damage (3 lb, 1d8), the Sling throws stones (1d4). A staff
# sling has no short range (0). Phrain's Bow, Seeker and Rainbow are bows too, Heartseeker an arrow.
BOW = ((50, 100, 170), PHB)
RANGES = [('staff sling', ((0, 60, 90), PHB)), ('sling', ((40, 80, 160), PHB)),
          ('bow', BOW), ('heartseeker', BOW), ('seeker', BOW), ('arrow', BOW),
          ('chatkcha', ((30, 60, 90), TKA)), ('chatchka', ((30, 60, 90), TKA)),
          ('dart', ((10, 20, 40), PHB)), ('javelin', ((20, 40, 60), PHB)),
          ('dagger', ((10, 20, 30), PHB)), ('net', ((10, 20, 30), CFH))]

FEET_PER_CELL = 4
UNITS_PER_CELL = areaproj.SHARED.range_units()  # shared weapon ranges
REACH = 26                          # sight (Scriptable::VOODOO_VISUAL_RANGE, 28) less the attacker's circle

FAR_TABLE = 'dsrange'               # rows: the weapons with a penalty within REACH; SHORT in yards
THROWN_SHORT = 10                   # yards: the one short range below the cap (besides none at all)
FLAG = 'DSFAR'                      # + <n>, GLOBAL: 0 PC n attacks nobody, 1 a target within THROWN_SHORT, 2 beyond


def yards(name):
    """(short, medium, long) of the weapon or ammunition with this base name."""
    n = name.lower()
    for frag, (rng, _) in RANGES:
        if frag in n:
            return rng
    raise ValueError(f'{name}: no 2e range in missilerange.RANGES')


def units(yd):
    """yards -> GemRB range units, rounded down."""
    return yd * 3 * UNITS_PER_CELL // FEET_PER_CELL


def itm_range(name):
    """The ITM header's range: the rules' long range, REACH at most. GemRB adds 1 to it (Inventory.cpp, wi.range)."""
    return min(units(yards(name)[2]), REACH) - 1


def text(name):
    s, m, l = yards(name)
    return f'Range: {s or "-"}/{m}/{l} yards'


def penalized(name):
    """True when a shot of this weapon can be a medium-range one within REACH."""
    s, m, _ = yards(name)
    assert units(m) >= REACH, f'{name}: long range within reach, DSMissileRange.py has no -5'
    assert s in (0, THROWN_SHORT) or units(s) >= REACH, f'{name}: blocks() measures only {THROWN_SHORT} yards'
    return units(s) < REACH


MEDIUM, CLEAR = 'DSMEDIUM', 'DSMEDCLR'


def write_creature_spells(out_dir):
    """DS2 only. Keep the modifier through saves like DSCOMBAT's DSMED local, removable by source."""
    import difficulty as d
    for name, effect in ((MEDIUM, d.fx(d.FX_TOHIT, -2, timing=d.TIMING_AFTER_BONUSES)),
                         (CLEAR, d.fx(d.FX_REMOVE_BY_RES, res=MEDIUM))):
        with open(os.path.join(out_dir, name + '.SPL'), 'wb') as f:
            f.write(d.write_spl([effect]))


def write_table(out_dir, names):
    """dsrange.2da. names: {ITM resref: base name} of the weapons a PC shoots or throws."""
    lines = ['2DA V1.0', '*', ' ' * 10 + 'SHORT']
    lines += [f'{res:<10}{yards(n)[0]}' for res, n in sorted(names.items()) if penalized(n)]
    open(os.path.join(out_dir, FAR_TABLE + '.2da'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')


def blocks():
    """Global-script blocks that keep FLAG<n>. They set it in their conditions and never fire (False()).
    PersonalSpaceDistance measures as an attack does (edge to edge, WithinPersonalRange)."""
    out = ['// how far off each PC\'s target is, for the range penalty (tools/missilerange.py)\n']
    for n in range(1, 7):
        target = [f'Exists(LastTargetedBy(Player{n}))', f'!StateCheck(LastTargetedBy(Player{n}),2048)']
        far = [f'NextTriggerObject(Player{n})', f'!PersonalSpaceDistance(LastTargetedBy(Myself),{units(THROWN_SHORT)})']
        for v, tests in ((0, []), (1, target), (2, target + far)):
            out.append('\n'.join(['IF', *('  ' + t for t in tests), f'  TriggerSetGlobal("GLOBAL{FLAG}{n}",{v})',
                                  '  False()', 'THEN', '  RESPONSE #100', '    NoAction()', 'END', '']))
    return '\n'.join(out)
