"""DS1 spells that creature spell sets list, as SPL V1 files (task creature-spell-spl).

  DSSP<id:03>.SPL   one per spell, id = DS1 SPIN id (Magic Missile DSSP009, Fireball DSSP028); the DS2 build
                    writes DS2_SPELLS instead, id = DS2 SPIN id (Ice Storm DSSP044; write(..., 'ds2'))
  DSP<shape><size>.PRO, projectl.ids   area projectiles of the area spells (task spell-area-projectiles)
  damage.2da, FIRE.wav, HIT_05-07.wav no damage hit animations, silent hit sounds (task spell-hit-animations);
                    instead each DS1 SPL plays DS1's own hit visual D1E<oid> and sound D1S<nnn> (HIT_FX)

Sources: the DS1 spell catalogue (ref/opends/docs/catalogues/spell-catalogue-ds1.md: range, duration, area,
damage dice, save, element mask "fx") and the DSUN.EXE reference (yuan-ti dsun-exe-reference.md: element bits,
"Without a save" effects, Blood Flow, Poisoned). Which spells: .okf/gameplay/creature-spell-sets.md.

Port choices (see .okf/gameplay/creature-spell-sets.md, "Spell files"):
- A spell scaling with caster level gets one extended header per level 1-9 (DS1 caps at 9); GemRB uses the
  highest header whose required level the caster has.
- A damaging spell with a save is save-for-half (feature block special word 2 = 1, GemRB IsSaveForHalfDamage);
  a spell with a condition is negated by the save.
- Area spells (AREA below) get a PRO V1.0 area projectile, listed in projectl.ids from 1 up (0 stays GemRB's
  default); their extended headers target a point (4) with projectile = ids value + 1. A burst explodes at the
  target at once (speed 0 puts it on the target point; GemRB's PEF_NO_TRAVEL would explode it at the caster),
  a line is a box centred on the target along the caster's facing (PEF_WALL: Projectile::SetupWall, trigger
  radius = length along the facing, explosion radius = width; 612E:2A99), a cone spreads from the caster
  (PAF_CONE). DS2's walls and Incendiary Cloud (DS2_AREA 'W') are PEF_WALL boxes across the caster's facing,
  as thick as DS2.EXE's area template says (DS2_WALL_THICKNESS; selftest reads the templates, task
  ds2-area-template-trace); a lasting area (DS2_LASTING: Incendiary Cloud, Prismatic Wall, Blade Barrier)
  re-hits once a round (task ds2-spell-walls).
  DS1 bursts and lines can hit their caster. Cones spare it (PSF_IGNORE_CENTER, task spell-area-hits-caster).
- Units (DSUN.EXE, task spell-area-size-check): DS areas and ranges are in sixteenths of a DS cell, and a DS
  cell is 48 port px, so 3 px each. A circle's radius is its area (8BEB:086F doubles it, 612E:2DCC takes
  half): Fireball 80 = 5 cells = 240 px. A cone reaches area / 2 and spans 2 * atan2(5, 4) = 103 degrees
  (Cone of Cold's template 26: width s, length 2s/5; 612E:2982). A line (template 13: width 2, length 8) is
  area wide and 4 * area long: Lightning Bolt 40 = 120 x 480 px.
- Ranges (8BEB:07F3): (record range + per level * caster level) * 4 sixteenths; a cone's range is its area
  (the port uses its reach, area / 2: a cone aimed farther in GemRB hits no one; bout_pacing failed so),
  touch (-1) 8 and a short reach (-2) 28 sixteenths. GemRB's range unit is 16 px across (Feet2Pixels), so
  IE range = sixteenths * 3 / 16. GemRB caps a casting range at the caster's visual range.

Usage: spells.py <override dir> writes them (the build calls write()); spells.py --selftest checks the files.
"""
import os
import struct
import areaproj
import sys

ROUND = 6                       # seconds
MAX_LEVEL = 9
DS2_MAX_LEVEL = 15
# SPL secondary type (header 0x27) of every psionic power SPL (game 'psi'): psionic-immune monsters carry 0xCD
# Protection:SecondaryType with it (actors.py PSI_IMMUNE_*). BG2 uses 1-13 and GemRB reads 4 as "pierce", so 14.
PSI_SECTYPE = 14
TURNABLE_SECTYPE = 16  # one shared Bounce:SecondaryTypeDec charge for Minor Spell Turning
# DS2 0x62AC5 level boundaries at 0x4D656, SPIN = record + 1. Exclude area templates
# (RESOURCE.GFF power +0x17 != FF). Remaining records pass 0x92115 at level 1.
DS2_TURNABLE = (set(range(1, 40)) | set(range(116, 166))) - {
    2, 5, 8, 12, 15, 16, 17, 22, 23, 25, 27, 28, 30, 33, 35, 37,
    116, 117, 120, 131, 136, 138, 141, 146, 151, 155, 156, 161, 162}
MISSILE_SECTYPE = 15            # DS2's scripted missiles (missile_spls): objects are immune (actors.missile_immune)
# The projectile every ranged weapon header fires (items.ext_header: field = value + 1): its own projectl.ids row
# and a plain single-target PRO (weapon_pro). Before, the field 2 pointed at row 1,
# the first area projectile (DSPB040), so a missile hit like a burst. Inertial Barrier's opcode 83 names it.
WEAPON_PRO = ('DSPWEAPN', 200)
# GemRB fires every melee hit with projectl.ids value 78 (ITMImporter, no MELEEHEADER_USESPROJECTILE): no area
# projectile may have it, or each hit strikes everyone in the area (ds2-level2-4-priest-spell-effects)
MELEE_PRO = 78
# GemRB opcode 12 damage types (param2 high word); DS element bits (spell +0x13) map to the first that fits
DMG = {'crushing': 0, 'acid': 0x10000, 'cold': 0x20000, 'electricity': 0x40000, 'fire': 0x80000,
       'poison': 0x200000, 'magic': 0x400000, 'slashing': 0x1000000}
SAVE = {'spells': 1, 'breath': 2, 'poison': 4, 'petr': 16}   # GemRB save flags: spell, breath, death
                                                               # (death/poison in 2e), polymorph (petrification)
WIZARD, PRIEST = 1, 2


def dmg(n, sides, bonus=0, kind='magic', save=None, half=True, timing=1, delay=0):
    """opcode 12: n d sides + bonus; save-for-half (or negates with half=False)."""
    return dict(op=12, p1=bonus, p2=DMG[kind], n=n, sides=sides, save=save, half=half and save is not None,
                timing=timing, dur=delay)


def cond(op, seconds, save='spells', p1=0, p2=0, timing=0, sb=0):
    """a condition opcode lasting `seconds` (timing 0), or permanent until cured (timing 1); `sb` is the
    save's modifier (Web's -2)."""
    return dict(op=op, p1=p1, p2=p2, save=save, timing=timing, dur=seconds, sb=sb)


def buff(op, seconds, p1=0, p2=0, timing=0):
    """a help: a condition opcode with no save."""
    return cond(op, seconds, None, p1, p2, timing)


def hp(n, sides, bonus, set_hp=False):
    """opcode 17 (diced): heal n d sides + bonus, or with `set_hp` set the hit points to that roll."""
    return dict(op=17, p1=bonus, p2=1 if set_hp else 0, n=n, sides=sides, save=None, timing=1, dur=0)


# Disease (task psionics-pm-exact-amounts). Every disease the port gives (Cause Disease, Harm, and a target's
# to Absorb Disease's user) is DISEASE_SPL cast by opcode 326 (splprot row 0, EA >= 0: always): 1 HP every
# 10 s (opcode 78) and spell state DISEASE_STATE (opcode 328 State:Set; special 1 picks the spell-state mode,
# FXOpcodes fx_set_state), which Absorb Disease tests (splprot row 141, SPLSTATE == param1). Every cure ends
# both (cure_disease: opcode 79, and 321 on DISEASE_SPL). gemrb/override/effects.ids names 0x148 State:Set.
DISEASE_SPL, DISEASE_STATE, STATE_SET_OP = 'DSDISEAS', 150, 0x148
SPLPROT_ANY, SPLPROT_SPELLSTATE = 0, 141
DISEASE_FX = [dict(op=78, p1=10, p2=3, timing=1, dur=0, save=None),
              dict(op=STATE_SET_OP, p1=0, p2=DISEASE_STATE, timing=1, dur=0, save=None, special=1)]


def disease(save='spells'):
    """the port's disease (DISEASE_SPL) on the target; `save` (vs spells by default, None: no save) negates."""
    return dict(op=326, p1=0, p2=SPLPROT_ANY, timing=1, dur=0, save=save, res=DISEASE_SPL)


def cure_disease():
    """ends the port's disease: opcode 79 and the marker (321 on DISEASE_SPL and on DSP148G, Absorb Disease's
    copy on its user: a 326 with target 1 casts at a point, fx_add_effects_list, so that copy is its own SPL)."""
    return [buff(79, 0, timing=1), dict(buff(321, 0, timing=1), res=DISEASE_SPL),
            dict(buff(321, 0, timing=1), res='DSP148G')]


# SPIN id: (name, type, level, DS range, levelled, effects(level) -> [effect]); names from SPIN (catalogue)
SPELLS = {
    42: ('Confusion', WIZARD, 4, 200, True, lambda L: [cond(128, (2 + L) * ROUND, sb=-2)]),
    9: ('Magic Missile', WIZARD, 1, 720, True,      # ((lvl+1)/2) missiles of 1d4+1, no save
        lambda L: [dmg(1, 4, 1) for _ in range(min((L + 1) // 2, 5))]),
    19: ("Melf's Acid Arrow", WIZARD, 2, 800, False,  # 2d4 acid (DS Acid condition: not ported)
         lambda L: [dmg(2, 4, kind='acid')]),
    23: ('Stinking Cloud', WIZARD, 2, 90, False,    # 1d6 rounds helpless (eff 33), save vs poison
         lambda L: [cond(39, 4 * ROUND, 'poison', p2=1)]),   # opcode 39 sleep, p2 1: damage does not wake
    28: ('Fireball', WIZARD, 3, 120, True, lambda L: [dmg(L, 6, kind='fire', save='spells')]),
    33: ('Lightning Bolt', WIZARD, 3, 400, True, lambda L: [dmg(L, 6, kind='electricity', save='spells')]),
    46: ('Ice Storm', WIZARD, 4, 0, False, lambda L: [dmg(3, 10, kind='crushing')]),
    54: ('Turn Pebble to Boulder', WIZARD, 4, 50, False, lambda L: [dmg(6, 6, kind='crushing')]),
    59: ('Cone of Cold', WIZARD, 5, 0, True, lambda L: [dmg(L, 6, kind='cold', save='spells')]),
    73: ('Cause Light Wounds', PRIEST, 1, -2, False, lambda L: [dmg(1, 8)]),
    79: ('Cause Fear', PRIEST, 1, 30, True, lambda L: [cond(24, L * ROUND)]),               # panic
    # hold, persons only: the Dark Sun boxed set (PDF p97) "all player character races except thri-kreen, plus
    # aarakocra, anakore, belgoi, and gith" (PHB p308: bipedal humans, demihumans, humanoids of man size or
    # smaller). Opcode 185 matching GENERAL (IDS 3) HUMANOID (1), which actors.cre_general sets for DS races 1-7
    # and pregens.pc_general for every PC but a thri-kreen.
    87: ('Hold Person', PRIEST, 2, 200, True,
         lambda L: [cond(HOLD_UNDEAD_OP, 2 * L * ROUND, p1=GEN_HUMANOID, p2=IDS_GENERAL)]),
    96: ('Cause Blindness or Deafness', PRIEST, 3, -2, False, lambda L: [cond(74, 0, timing=1)]),  # blind
    98: ('Cause Disease', PRIEST, 3, -2, False,   # diseased: 1 HP every 10 s until cured
         lambda L: [disease()]),
    109: ('Blood Flow', PRIEST, 4, -2, False,     # others, if they fail: Paralyzed 1d4 rounds (own-side heal: no)
          lambda L: [cond(109, 3 * ROUND)]),
    115: ('Dehydrate', PRIEST, 4, -2, True, lambda L: [dmg(2, 6, L)]),
    120: ('Poison', PRIEST, 4, -2, False,         # Poisoned: dies (1000) when the count (10 rounds) runs out
          lambda L: [dmg(0, 0, 1000, 'poison', 'poison', half=False, timing=4, delay=10 * ROUND)]),
    132: ('Flame Strike', PRIEST, 5, 180, False, lambda L: [dmg(6, 8, kind='fire', save='spells')]),
    137: ('Slay Living', PRIEST, 5, 90, False,    # 4d8; unsaved: 1000 (DSUN "without a save")
          lambda L: [dmg(4, 8), dmg(0, 0, 1000, save='poison', half=False)]),
    # cures no DS1 creature casts: the healer's Healing service sells them (task temple-services)
    72: ('Cure Light Wounds', PRIEST, 1, -2, False, lambda L: [hp(1, 8, 0)]),               # 1-8 (catalogue)
    95: ('Cure Blindness', PRIEST, 3, -2, False,    # SPIN 'Cure Blindness or Deafness': the port's Cause
         lambda L: [buff(75, 0, timing=1), buff(81, 0, timing=1)]),  # Blindness only blinds; and it fits a store row
    97: ('Cure Disease', PRIEST, 3, -2, False, lambda L: cure_disease()),                   # ends Cause Disease
    113: ('Cure Serious Wounds', PRIEST, 4, -2, False, lambda L: [hp(2, 8, 1)]),            # 3-17 (catalogue)
    119: ('Neutralize Poison', PRIEST, 4, -2, False,    # cure poisoned (11); and DS Poisoned: the Poison
          lambda L: [buff(11, 0, timing=1),             # spell's pending kill (321 removes all DSSP120 effects,
                     dict(buff(321, 0, timing=1), res='DSSP120')]),   # the delayed one too)
    136: ('Raise Dead', PRIEST, 5, -2, False,      # non-elves only; the survival roll and the CON loss: RAISE_*
          lambda L: [apply_if(SPLPROT_NOT_ELF, 0, RAISE_HUB)]),
}
# the catalogue's description (DSUN, extract/ds1/records/spells.json) of the spells a store sells
DESCS = {72: "Heals 1 to 8 pts, up to recipient's normal maximum hit points.",
         95: 'Counters the effects of cause blindness or deafness.',
         97: 'Removes the effects of disease caused by some monsters or cause disease spells.',
         113: "Heals 3 to 17 hit points, up to the recipient's normal maximum.",
         119: 'Detoxifies any sort of poison or venom.',
         136: 'Can bring one non-elf character back to life. The raised character loses 1 pt of Constitution '
              'permanently.'}


def apply_if(row, value, res):
    """opcode 326 (ApplyEffectsList): cast `res` on the target when splprot.2da row `row` holds (`value` in
    param1 for a row whose VALUE is -1). GemRB's shared splprot rows used: 16 race != elf, 157 CON >= n,
    158 CON < n (unhardcoded/shared/splprot.2da; relation 4 is >=, 2 is <, ie_types.h DiffMode)."""
    return dict(op=326, p1=value, p2=row, timing=1, dur=0, save=None, res=res)


# Raise Dead (task raise-dead-con-loss; user decision 2026-12-06: the books' rules). DS1 (manual p10, SPIN 136
# text): a raise costs 1 CON for good, CON caps the raises, elves cannot be raised. 2e (PHB p491, p32): the
# raised must pass a resurrection survival roll by current CON, a failure is dead for good, the raised wakes
# at 1 HP (GemRB's opcode 32 Actor::Resurrect sets 1 HP). Athas's survival chances replace the PHB's: Campaign
# Setting Revised and Expanded p137, Table II (CON: %). A spell file cannot test "CON == n", so DSSP136 casts
# the hub on a non-elf; the hub casts one gate per band (CON >= lo), the gate casts the band's roll (CON < hi+1).
# The roll spell's effects share GemRB's one 0-99 roll per cast (EffectQueue::AddAllEffects): below the chance
# it raises and takes 1 CON (opcode 10 timing 1: the base score), else it bars DSSP136 from the corpse for good
# (opcode 206). The cap: CON drops 1 per raise, so starting CON - raises = CON; raises <= starting CON is
# CON >= 1 before the next raise; the port also refuses CON 1 (no band), so a raise never leaves CON 0. CON 2
# uses Table II's lowest row (CON 3, 40%).
SURVIVAL = {3: 40, 4: 45, 5: 50, 6: 55, 7: 60, 8: 65, 9: 70, 10: 75, 11: 80, 12: 85, 13: 90, 14: 92, 15: 94,
            16: 96, 17: 97, 18: 98, 19: 99, 20: 99, 21: 99, 22: 99, 23: 99, 24: 100, 25: 100}
RAISE_MIN_CON, MAX_CON = 2, 25
SPLPROT_NOT_ELF, SPLPROT_CON_GE, SPLPROT_CON_LT = 16, 157, 158
RAISE_HUB = 'DSRAISE'
# DS's REQUEST 1 (REST_RAISE: DS1 GPL 75 the Wyrm's healing chamber, GPL 66 the Genie, GPL 12 the Druid; DS2's
# arm 1 is the same) raises the fallen without Raise Dead's cost (cluebook p59: "resurrected without losing
# Constitution points"): opcode 32 only, no roll, no CON loss; the translator casts it on each PC before
# RestParty() (translate/actions.py), and the rest then heals the raised.
FREE_RAISE = 'DSRAISEF'
FREE_RAISE_FX = [dict(op=32, p1=0, p2=0, timing=1, dur=0)]


def raise_bands(sid=136):
    """[(lowest CON, highest CON, survival %)]: runs of CON scores with the same chance, from RAISE_MIN_CON."""
    bands = []
    for con in range(RAISE_MIN_CON, MAX_CON + 1):
        # DS2 0x667BB: d100 strictly below 70 + 5 * (CON - 9).
        pct = min(100, 24 + 5 * con) if sid == 204 else SURVIVAL[max(con, 3)]
        if bands and bands[-1][2] == pct:
            bands[-1] = (bands[-1][0], con, pct)
        else:
            bands.append((con, con, pct))
    return bands


def raise_roll(pct, sid=136):
    """Raise and lose 1 CON on 0..pct-1, else bar this game's Raise Dead from the corpse."""
    win = (pct - 1, 0)                          # feature prob1 (max), prob2 (min)
    fx = [dict(op=32, p1=0, p2=0, timing=1, dur=0, prob=win),
          dict(op=10, p1=-1, p2=0, timing=1, dur=0, prob=win)]
    if pct < 100:
        fx.append(dict(op=206, p1=0, p2=0, timing=1, dur=0, res=resref(sid), prob=(99, pct)))
    return fx


def raise_spls(sid=136):
    """{resref: [effect]} of Raise Dead's sub-spells: the hub, a gate and a roll per band."""
    bands = raise_bands(sid)
    out = {RAISE_HUB: [apply_if(SPLPROT_CON_GE, lo, f'DSRG{lo:02d}') for lo, _, _ in bands]}
    for lo, hi, pct in bands:
        out[f'DSRG{lo:02d}'] = [apply_if(SPLPROT_CON_LT, hi + 1, f'DSRS{lo:02d}')]
        out[f'DSRS{lo:02d}'] = raise_roll(pct, sid)
    return out


def request_subs():
    """the SPLs DS2 REQUEST codes put on creatures (translate.ds2req)."""
    from translate import ds2req as R
    # FIRST_STRIKE: +30 on d100-like initiative for a side means it acts first. GemRB: an attack round starts after
    # weapon speed - IE_PHYSICALSPEED + (d6 - 4), clamped to 0-10 (Actor::PerformAttack): +13 / -13 gives 0 / 10
    return {'DSFSTR0': [buff(190, R.FIRST_STRIKE_SECS, 13)], 'DSFSTR1': [buff(190, R.FIRST_STRIKE_SECS, -13)],
            R.DEF17: [dict(buff(205, 0, 0, PSI_SECTYPE, timing=1), resist=0)],      # 0: nothing dispels it
            **{record_res(n): fx() for n, fx in DS2_RECORD_CASTS.items()},
            **{record_res(n): fx() for n, fx in DS2_CREATURE_MISSILES.items()}}


# Fixed-level MISSILE casts (translate.actions.ds2_missile) take precedence over learnable spells. Use the level
# the script gives. 11 Shocking Grasp: GPL 184@0x039d, the tome's jolt, level 10: 1d8 + 1 a level, no save
# 173 Dehydrate: GPL 137@0x01d9, level 15 capped at 10 (ovr24+0x1fc5).
DS2_RECORD_CASTS = {11: lambda: [dmg(1, 8, 10, 'electricity')], 173: lambda: [dmg(2, 6, 10)]}

# Single-object REQUEST 46. Use just the effects, even for a caster-only buff or an area dispel.
# The level digits at these sites are 12 or 14 (damage capped at 10). Disintegrate has no dice:
# save vs poison or die. Give the missile a second to land so the sender can finish its actions
# when it is itself the victim (GPL 146 still places the clones and orders the attack).
DS2_CREATURE_MISSILES = {
    9: lambda: DS2_SPELLS[9][5](10),
    27: lambda: DS2_SPELLS[151][5](99),  # wizard Dispel Magic uses the priest effect
    29: lambda: [dmg(5, 6, kind='fire')],  # Flaming Arrow
    43: lambda: DS2_SPELLS[43][5](12),
    54: lambda: DS2_SPELLS[54][5](10),
    175: lambda: [dmg(2, 6, 10, 'fire', 'spells')],  # Focus Heat
    237: lambda: [cond(13, 1, 'poison', p2=4, timing=4)],
    241: lambda: PSIONICS[144][5](12),  # Inertial Barrier
}


def record_res(sid):
    """The single-target SPL of a scripted DS2 record (one-based id)."""
    return f'DSMR{sid:03d}'


# The area spells a script's MISSILE casts at a cell (translate.actions.ds2_missile; GPL 1, 16, 18, 86, 87, 89, 101, 164,
# 185, 187, 188, 226, 312, 322, 325), each at the level in the script's number. DSUN.EXE rolls the dice at level 10 at
# most (ovr24+0x1fc5). An SPL of its own per level: a creature's has headers for levels 1-9 only.
DS2_MISSILE_AREAS = (23, 28, 33, 44, 59, 70, 84, 91, 94, 151)
# (SPIN, packed first and last cells) -> projectile and SPL name. All four shots roll at the cap.
DS2_FIRE_WALLS = {(55, 42021, 56021): 'DSFW312', (55, 35041, 35047): 'DSFW317L',
                  (55, 63040, 63047): 'DSFW317R', (208, 69037, 74042): 'DSFW164'}
DEATH_FOG = 'DSFOG008'
FOG_FIELDS = {k: f'DSFOG8{k}' for k in range(1, 5)}
# DSUN ovr24+1fc5 clamps the level before rolling the power record's damage.
# Separate handlers (Crumble, Vampiric Touch), timers and templates use the actual level.
DS2_DAMAGE_LEVEL = 10
DS2_LEVEL_DAMAGE = {2, 9, 11, 28, 33, 34, 55, 59, 70, 84, 175, 223}
MISSILE_MAX_LEVEL = DS2_DAMAGE_LEVEL
MISSILE_CASTER, MISSILE_CASTER_CRE = 'DSMISSC', 'D1MISSC'     # who casts it: an invisible helper (build_game.py)
# The helper goes by itself: core.order_actions moves the DestroySelf lines of a list to its end, where the name finds only
# the newest of several helpers
MISSILE_CASTER_BAF = '''// casts one scripted missile (translate/actions.py ds2_missile) and goes
IF
  Global("DSCAST","LOCALS",0)
THEN
  RESPONSE #100
    SetGlobal("DSCAST","LOCALS",1)
    SetGlobalTimer("DSGO","LOCALS",3)
END

IF
  Global("DSCAST","LOCALS",1)
  GlobalTimerExpired("DSGO","LOCALS")
THEN
  RESPONSE #100
    DestroySelf()
END
'''


def missile_res(sid, level):
    """the SPL of area spell `sid` as a script's missile of `level`."""
    level = min(max(level, 1), MISSILE_MAX_LEVEL) if DS2_SPELLS[sid][4] else 1
    return f'DSMC{sid:03d}{level:X}'


FIREBALL_MISSILES = (28, 84)


def missile_ids():
    """DS2 REQUEST 46 follows both the weapon row and all area rows, including fog fields."""
    last = max(WEAPON_PRO[1], pro_value(len(projectiles('ds2')) - 1))
    return {oid: last + i for i, oid in enumerate((8105, 8106, 8108, 8109, 8111, 8115), 1)}


def missile_pro(oid, name):
    """Only the scripted Fireballs use the travelling burst. Other shots retain their separate
    per-creature effects or (Lightning Bolt) PEF_WALL geometry."""
    b = bytearray(pro(*DS2_AREA[28]) if oid == 8105 else weapon_pro())
    struct.pack_into('<H', b, 0x0a, 20)
    struct.pack_into('<8s', b, 0x104, name.encode('ascii'))
    b[0x133] = 1 if oid == 8111 else 16
    return b


def missile_spls():
    """{name: SPL} of every spell and level missile_res names."""
    made = {missile_res(sid, lv): spl(sid, -1, -1, 'ds2', at=lv)
            for sid in DS2_MISSILE_AREAS for lv in range(1, MISSILE_MAX_LEVEL + 1 if DS2_SPELLS[sid][4] else 2)}
    names = [p[0] for p in projectiles('ds2')]
    for (sid, _, _), name in DS2_FIRE_WALLS.items():
        fx = dmg(2, 6, 10, 'fire') if sid == 55 else dmg(4, 4, 10, 'fire')
        made[name] = sub_spl(-1, [fx], 4 if sid == 55 else 5, pro_value(names.index(name)) + 1,
                             WIZARD if sid == 55 else PRIEST)
    # Roll once on the helper at the fog centre, before any targets are selected.
    pick = rolled(4, lambda k: dict(op=148, p1=0, p2=1, timing=1, dur=0, tgt=1,
                                    res=FOG_FIELDS[k], resist=NO_RESIST))
    made[DEATH_FOG] = sub_spl(-1, pick, 6, kind=WIZARD)
    for name in FOG_FIELDS.values():
        made[name] = sub_spl(-1, [dmg(12, 2, kind='acid')], 6, pro_value(names.index(name)) + 1, WIZARD)
    return made


def sub_spl(name_ref, effects, level, projectile=1, kind=PRIEST, hit_range=None):
    """One header for opcode 326, a scripted projectile or a close-range hit response."""
    hdr = bytearray(0x72)
    hdr[0:8] = b'SPL V1  '
    struct.pack_into('<ii', hdr, 0x08, name_ref, name_ref)
    struct.pack_into('<H', hdr, 0x1c, kind)
    struct.pack_into('<I', hdr, 0x34, level)
    struct.pack_into('<H', hdr, 0x38, 1)
    ext = bytearray(0x28)
    ext[0], ext[0x0c], ext[0x0d] = 1, 3, 1                          # standard, a dead actor, 1 target
    if hit_range is not None:
        ext[0x0c] = 1  # living actor, checked against LastHitter by opcode 232
    if projectile != 1:
        hdr[0x27] = MISSILE_SECTYPE
        ext[0x0c], ext[0x0d] = 4, 0
    struct.pack_into('<H', ext, 0x02, 2)
    struct.pack_into('<HHH', ext, 0x0e, hit_range or (100 if projectile != 1 else 1), 1, 0)
    struct.pack_into('<HH', ext, 0x1e, len(effects), 0)
    struct.pack_into('<H', ext, 0x26, projectile)
    struct.pack_into('<IHIHH', hdr, 0x64, 0x72, 1, 0x72 + 0x28, 0, 0)
    return bytes(hdr) + bytes(ext) + b''.join(feature(e, level) for e in effects)


# SPIN id: (shape, DS area); Cone of Cold's area is 40 per level, one projectile per caster level
AREA = {23: ('B', 40), 28: ('B', 80), 42: ('B', 240), 46: ('B', 80), 132: ('B', 20), 33: ('L', 40), 59: ('C', 40)}
PAF_CONE, PEF_WALL, PSF_IGNORE_CENTER = 0x800, 0x8000, 16
LINE_LENGTH = 4    # a line's length / its width (DS area template 13: width 2, length 8; 612E:2A99)
WALL_DELAY = 30    # ticks a wall target is immune after its hit; the wall itself lasts Delay * count 0 = one pass
PAF_ALLIES = 0xC0   # GemRB PAF_TARGET (enemy|party bits): the caster's allies only (Projectile::CalculateTargetFlag)
PAF_ENEMIES = 0x40  # GemRB PAF_ENEMY: the caster's enemies only, neutrals not (a hostile caster's sides swap)
CONE_WIDTH = 103   # degrees: 2 * atan2(5, 4), Cone of Cold's DS area template 26 (width 5, length 2)
# SPIN id: DS range added per caster level (the record's byte -0x04; DSUN.EXE 3CB4:0037 + 0x20 * (id - 1))
RANGE_PER_LEVEL = {9: 120, 28: 80, 33: 40, 46: 20, 54: 10, 59: 20}
PX_PER_SIXTEENTH = areaproj.SHARED.length(1)   # one original pixel, shared SPL and PRO

# DS1's own hit effect per spell (task spell-hit-effects-ds1), from its DSUN.EXE power record (file 0x41F70 +
# 0x20 * (id - 1)): the hit object (+0x14, an OJFF id in SEGOBJEX.GFF) or, when that is -1, the area FX of its
# AoE template (+0x17 indexes 18-byte rows at file 0x41C10, FX object at row +3), and the hit sound (+0x16, a
# BVOC id). Per spell, not per element: Fireball and Cone of Cold sound 95, Magic Missile and Lightning Bolt 97.
# SPIN id: (FX object, BVOC id)
HIT_FX = {9: (8211, 97), 19: (8200, 94), 23: (8307, 96), 28: (8405, 95), 33: (8210, 97), 46: (8412, 97),
          42: (8302, 96),
          54: (8213, 98), 59: (8420, 95), 73: (8300, 97), 79: (8302, 95), 87: (8302, 96), 96: (8300, 98),
          98: (8300, 95), 109: (8308, 97), 115: (8308, 95), 120: (8300, 95), 132: (8406, 97), 137: (8219, 98),
          72: (8309, 98), 95: (8307, 98), 97: (8307, 98), 113: (8309, 98), 119: (8307, 95), 136: (8309, 98)}
POWER_TABLE, AOE_TABLE = 0x41F70, 0x41C10   # DS1 DSUN.EXE file offsets
FX_FRAMES = 8   # an FX object with one image (the area FX, no SCMD) shows 8 BAM frames, about 0.5 s (a guess)


# DS2 SPIN -> (hit OJFF, BVOC), including template objects. Cross-checked against
# RESOURCE.GFF and DSUN.EXE below. Absent fields (-1 and 0xff) stay absent.
DS2_HIT_FX = {
    1: (None, 10), 2: (8406, 109), 3: (8300, 9), 4: (8204, 200), 5: (8302, 124),
    6: (8309, 59), 7: (8301, 59), 8: (8411, 219), 9: (8002, 98), 10: (8301, 59),
    11: (8218, 20), 12: (8407, 125), 13: (8302, 59), 14: (None, 59), 15: (8406, 8),
    16: (8407, 125), 17: (8300, 63), 18: (8305, 59), 19: (8200, 62), 20: (8309, 223),
    21: (8301, 9), 22: (8302, 222), 23: (8307, 219), 24: (8309, 9), 25: (8421, 63),
    26: (None, 223), 27: (8002, None), 28: (8405, 110), 29: (8208, None), 30: (8308, 10),
    31: (8302, None), 32: (8302, 223), 33: (8210, 109), 34: (8212, 8), 35: (8300, 10),
    36: (8301, 9), 37: (8308, 110), 38: (None, 223), 39: (8221, 157), 40: (8302, 220),
    41: (8302, 223), 42: (8217, 149), 43: (None, 135), 44: (8412, 110), 45: (8305, 12),
    46: (None, 12), 47: (None, 10), 50: (8300, 223), 51: (8407, 63), 53: (8301, 128),
    54: (8213, 62), 55: (8419, 135), 56: (8420, 208), 57: (8302, 12), 58: (8300, 219),
    59: (8420, 110), 60: (8300, 12), 61: (8308, 8), 62: (8302, 12), 63: (8302, 63),
    64: (8302, 223), 65: (8300, 222), 66: (8300, 132), 67: (8408, 10), 68: (8417, 8), 69: (None, 223),
    70: (8210, 110), 73: (8426, 182), 74: (8410, 10), 76: (8308, 108),
    81: (8216, 9), 82: (8300, 8), 84: (8405, 110),
    85: (None, 190), 87: (8305, 59), 91: (8422, 124), 94: (8427, 8), 97: (8300, 219), 100: (8300, 180),
    101: (8415, 12), 105: (8219, 183), 106: (8209, 8), 107: (8300, 219),
    116: (8301, 9),
    117: (8305, 110), 118: (8309, 59), 119: (8300, 110), 120: (8308, 219), 121: (8301, None),
    122: (8204, 62), 123: (8301, 9), 124: (8308, 9), 125: (8302, 110), 126: (8301, 9),
    127: (None, None), 128: (8301, 9), 129: (8215, 9), 130: (8301, 9), 131: (8416, 63),
    132: (8302, 9), 133: (8300, None), 134: (None, 12), 135: (None, 10), 136: (8302, 110),
    137: (8302, 223), 138: (8000, 59), 139: (8301, 9), 140: (8301, 9), 141: (8410, 110),
    142: (8220, 10), 143: (8214, 160), 144: (8208, None), 145: (None, None), 146: (8407, 63),
    147: (8307, 9), 148: (8300, 180), 149: (8307, 9), 150: (8300, 180), 151: (8002, None),
    152: (None, 160), 153: (None, None), 154: (8301, 9), 155: (8404, 71), 156: (8308, 59),
    157: (8301, 9), 158: (8307, 9), 159: (8012, 110), 160: (8307, 59), 161: (8300, 124),
    162: (8424, 71), 163: (8202, 8), 164: (8309, 10), 165: (8300, 227), 166: (8305, 12),
    167: (8308, 160), 168: (8307, 9), 169: (8307, 12), 170: (8213, 128), 171: (8309, 59),
    172: (8308, 183), 173: (8308, 110), 174: (8403, 124), 175: (8308, 11), 176: (8307, 59),
    177: (8302, 56), 178: (None, 135), 179: (8307, 59), 180: (8300, 18), 181: (8419, 135),
    182: (8304, 208), 183: (8301, 9), 184: (8220, 9), 185: (8301, 9), 186: (8304, 10),
    187: (8003, 5), 188: (None, 59), 189: (8404, 13), 190: (8300, None), 191: (8300, 135),
    192: (8300, 131), 193: (8300, 208), 194: (8305, 5), 195: (8307, 59), 196: (8416, 180),
    197: (None, None), 198: (8305, 12), 199: (8406, None), 200: (8413, None), 201: (8301, 59),
    202: (8409, 63), 203: (8309, 125), 204: (8309, 9), 205: (8219, 179), 206: (8403, 124),
    207: (8403, 128), 208: (8419, 135), 209: (8432, 110), 210: (8207, 109), 211: (8309, 59),
    212: (8012, 183), 213: (None, 5), 214: (None, None), 215: (8425, 128), 216: (8309, 59),
    217: (8302, 149), 218: (8300, 118), 219: (8300, 135), 220: (8300, 131), 221: (8300, 208),
    222: (8300, 227), 223: (8419, 109), 224: (8403, 5), 225: (8309, 59), 226: (8219, 18),
    227: (8403, 118), 228: (8209, 109), 229: (3027, None), 230: (3029, None), 231: (3030, None),
}


def hit_fx_name(oid):
    return f'D1E{oid:05d}'   # translate.core.effect_name: the one-shot BAM sprites.effect_bam writes in Stage A


def hit_effects(sid, game='ds1'):
    """Play the target visual and sound before damage so a killing hit still shows them. No save."""
    if game == 'ds2' and sid in DS2_HIT_FX:
        oid, snd = DS2_HIT_FX[sid]
        fx = []
        if oid is not None:
            fx.append(dict(op=215, p1=0, p2=0, timing=1, dur=0, res=f'D2E{oid:05d}'))
        if snd is not None:
            fx.append(dict(op=174, p1=0, p2=0, timing=1, dur=0, res=f'D2S{snd:03d}'))
        return fx
    if game != 'ds1' or sid not in HIT_FX and sid not in ITEM_HIT_FX:
        return []
    oid, snd = HIT_FX.get(sid) or ITEM_HIT_FX[sid]
    sound = [dict(op=174, p1=0, p2=0, timing=1, dur=0, res=f'D1S{snd:03d}')]
    if oid is None:   # no hit object and no AoE template (Armor, Fire Shield): the sound only
        return sound
    return [dict(op=215, p1=0, p2=0, timing=1, dur=0, res=hit_fx_name(oid))] + sound


def hit_fx_from_exe(exe, sid):
    """(FX object, BVOC id) of DS1 spell `sid` read from DSUN.EXE bytes (selftest cross-check of HIT_FX)."""
    rec = exe[POWER_TABLE + 0x20 * (sid - 1):][:0x20]
    hit, snd, aoe = struct.unpack_from('<hBb', rec, 0x14)
    if hit == -1:
        if aoe == -1:
            return None, snd
        hit, = struct.unpack_from('<h', exe, AOE_TABLE + 18 * aoe + 3)
    return hit, snd


def same(ds1_sid):
    """a DS1 spell's effects, for the DS2 spell of the same name."""
    return SPELLS[ds1_sid][5]


NONE = lambda L: []   # effect not ported: castable, does nothing

# No dynamic sight blocker. The wall renews ordinary invisibility once per round.
WALL_OF_FOG = ('Wall of Fog', WIZARD, 1, 360, True, lambda L: [buff(20, ROUND)])
TURN, HOUR = 10 * ROUND, 600 * ROUND
# DS "indefinite" (unit -9999: DS2's ovr24+0x17B6 sets no timer): Charmed and Stuck last the fight (DS1: yuan-ti
# LastingEffects.FightOnly; what ends them in DS2 is not traced)
FIGHT = 5 * TURN
# DS2's "0d0 rounds" conditions (Channel Stench, Heat Exhaustion): duration 0 is a timer due at once, and DS2's
# combat round (ovr4+0xC90) adds 60 to the clock and then fires every timer due, so the condition ends with the
# round it was cast in (ds2_duration). GemRB rounds are not one shared clock: one round.
MIN_ROUND = ROUND


def curse(seconds, save='spells'):
    """DS2 Cursed (22): -1 to hit (0x859ff). Neither save modifier (0x83606, 0x8dfc4) checks it."""
    return [cond(54, seconds, save, p1=-1)]


def ds2_slow(seconds, save='spells'):
    """Only Slowed 91 takes -4 to hit (0x85a06). Improved Slow uses 52. Neither changes saves."""
    return [cond(40, seconds, save), cond(54, seconds, save, p1=-4)]


def bless(L):
    """DS condition Blessed: +1 to hit and saves (yuan-ti CombatRules)."""
    return [buff(54, 6 * ROUND, p1=1)] + [buff(op, 6 * ROUND, p1=1) for op in range(33, 38)]


# DS1 conditions 24, 38, 72 (ds1-level1-priest-spell-effects; yuan-ti dsun-exe-reference "Conditions",
# "Armour class", 80F5:119C saves, the effect handlers' 80/86/90 row).
IE_ALIGN_EVIL = (0x13, 0x23, 0x33)   # alignmen.ids LE NE CE = DS alignment 3, 6, 9 (80F5:377E; actors.ds_alignment)
IDS_ALIGNMENT, GEN_UNDEAD = 8, 4   # BonusAgainstCreature's ids 8; GENERAL UNDEAD (actors.cre_general, race 9)
WARD_STATE = 151                      # spell state, beside DISEASE_STATE. Stat 166 is IE_MELEETOHIT.
SHILLELAGH_ITM = 'DI30024'          # DS1 RDFF 30024, the 2d4 club 7372:0D93 puts in the caster's hand
DS2_SHILLELAGH_ITM = 'DI06975'        # DS2 RDFF 6975 (+1 Shillelagh, 2d4 club; RDFF 30024 is Arrow of harm in DS2)


def protection_from_evil(L):
    """Protection from Evil (38): AC 2 better (80F5:39B7) and +2 to saves (80F5:119C) against an evil attacker or
    caster. Opcode 219 ACVsCreatureType, one per evil alignment (EffectQueue::BonusAgainstCreature matches IDS 8
    ALIGNMENT exactly; parameter 3 = 0 is GemRB's default bonus 2), which both Actor::GetDefense and the save read."""
    return [buff(219, 3 * L * ROUND, p1=a, p2=IDS_ALIGNMENT) for a in IE_ALIGN_EVIL]


def invisible_to_undead(L):
    """Invisibility to Undead (24): an undead (race 9, the port's GENERAL UNDEAD) cannot see the warded creature
    (80F5:31AB). Opcode 100 Protection:Creature with GENERAL (pair 3) UNDEAD: GemRB's object matching skips it
    for an undead's script objects (Matching.cpp), so undead do not pick it as a target. Not ported: DS ends it
    when the creature attacks or casts (one charge, 80F5:0008), GemRB has no such break for opcode 100.
    No script trigger reads opcode 100, so a marker lasts as long: spell state WARD_STATE (opcode 328), which
    the combat AI (dscombat.py) asks before it goes after a PC by name."""
    return [buff(100, 6 * ROUND, p1=GEN_UNDEAD, p2=IDS_GENERAL),
            dict(buff(STATE_SET_OP, 6 * ROUND, p2=WARD_STATE), special=1)]


def shillelagh(L, itm=SHILLELAGH_ITM):
    """Shillelagh (DS1 cond 72, DS2 SPIN 127): the caster's hand holds the 2d4 club (DS1 DI30024, DS2 DI06975)
    while it lasts. Opcode 111 Item:CreateMagic puts it in the magic weapon slot (slottype.2da row 34) and equips
    it; a timed one turns into Item:Remove when it ends (fx_create_magic_item, MaybeTransformTo). DS refuses with
    a weapon in hand; GemRB's magic slot simply takes over from it until the club goes."""
    return [dict(buff(111, (4 + L) * ROUND, p1=1), res=itm)]


def stuck(seconds, save='spells', sb=0):
    """DS2 condition 66 Cannot Move: movement rate 0% (opcode 176), the creature still fights and casts."""
    return [cond(176, seconds, save, p1=0, p2=2, sb=sb)]


def no_attacks(seconds, save):
    """DS2 condition 65 No Attacks: as DS1's Can't Attack (Stinking Cloud), opcode 39 sleep that damage does
    not wake."""
    return [cond(39, seconds, save, p2=1)]


# DS2's level 2-4 priest spells (task ds2-level2-4-priest-spell-effects). "exe" below is DS2 DSUN.EXE: the spell
# handlers are ovr10's (file 0x642E0; switch at +0x140C, keyed by SPIN id - 1), the condition tests read a bitset
# (bit = code) in the to-hit (0x8599E), armour class (0x85BA7) and initiative (0x8594B) functions.
DS2_FLAME_BLADE_ITM, DS2_BRAMBLESTAFF_ITM, DS2_SPIRIT_HAMMER_ITM = 'DI06976', 'DI06978', 'DI06977'
DS2_STONE_SHAPE_ITM = 'DI00608'       # RDFF 608, a great axe (exe +0x2363)
SPLPROT_ALLY, SPLPROT_ENEMY, SPLPROT_GENERAL_EQ = 49, 51, 134
SPLPROT_STR_GE, SPLPROT_STR_LT = 155, 156
TARGET_PARTY = 3                      # SPL feature target: every party member
ENTRANCED_SEX, IDS_SEX = 99, 7        # Music of the Spheres: the listener's GENDER mark; BonusAgainstCreature's ids 7
DS2_DUST_DEVIL = 569                  # OJFF id of DS2's Dust devil
DS2_SUMMONS = {66: 567, 190: 422, 191: 423, 192: 424, 193: 425}   # Shadow, Air, Fire, Earth, Water
STR_RANGE = range(4, 26)              # Strength of One: the scores it can raise a member to


def conjured(itm, rounds):
    """a conjured weapon in the caster's magic weapon slot for `rounds`, as Shillelagh (opcode 111)."""
    return [dict(buff(111, rounds * ROUND, p1=1), res=itm)]


def ds2_aid(L):
    """Aid 128: Blessed (record condition 9) and 1d8 extra hit points (exe +0x2294) for 1 + L rounds."""
    secs = (1 + L) * ROUND
    return [dict(e, dur=secs) for e in bless(L)] + rolled(8, lambda k: buff(18, secs, p1=k))


def ds2_barkskin(L):
    """Barkskin 130: AC at worst 6 - level / 4 (exe 0x85C3A); +1 to saves (spell text)."""
    secs = (4 + L) * ROUND
    return [buff(0, secs, p1=6 - L // 4, p2=16)] + [buff(op, secs, p1=1) for op in range(33, 38)]


def ds2_find_traps(L):
    """Find Traps 134: Detect Traps for 3 turns. Opcode 150 looks once (param2 0: always finds), so one look every
    other round, the first at once."""
    return [buff(150, 0, timing=1)] + [buff(150, k * ROUND, timing=4) for k in range(2, 3 * TURN // ROUND, 2)]


def ds2_music(L):
    """Music of the Spheres 138: an Entranced creature (33) cannot pick the priest who cast it as its target (exe
    0x5C526), 10 + L rounds, save vs spells. The listener's GENDER becomes a mark of its own (opcode 72) and the priest
    has Protection:Creature (opcode 100) against that mark, so only the listeners that failed are barred."""
    secs = (10 + L) * ROUND
    return [cond(72, secs, p1=ENTRANCED_SEX, p2=5), dict(buff(100, secs, p1=ENTRANCED_SEX, p2=IDS_SEX), tgt=1)]


def ds2_prayer_sub(ally, L):
    return f'DSPRAY{"A" if ally else "E"}{L:X}'


def ds2_prayer(L):
    """Prayer 156: +1 to hit and saves for the priest's side, -1 for the other (exe 0x85A81, 0x83492), L rounds."""
    return [apply_if(SPLPROT_ALLY, 0, ds2_prayer_sub(True, L)), apply_if(SPLPROT_ENEMY, 0, ds2_prayer_sub(False, L))]


def ds2_remove_curse(L):
    """Remove Curse 158: cursed items come off (opcode 26) and Cursed ends (spell text). The exe's handler (+0x2031)
    restores drained Strength, which nothing in the port drains."""
    return [buff(26, 0, timing=1)] + [dict(buff(321, 0, timing=1), res=resref(s)) for s, c in DS2_EFF.items() if c == 22]


# Remove Paralysis 160 (exe +0x1EC0): ends Slowed, Paralyzed, Petrified, No Attacks, Cannot Move, Can't Cast and 67
DS2_PARALYSIS = (91, 69, 70, 65, 66, 68, 67, 52)   # and 52, DS2's other 'Slowed' (Improved Slow), as the text says
DS2_PARALYSIS_MONS = (270, 286, 287, 300, 304)     # the monster powers (MONS) that give one of them


def ds2_remove_paralysis(L):
    """cure hold (162) and stone to flesh (43); the rest by the spell that gave it (321)."""
    gone = [resref(s) for s, c in DS2_EFF.items() if c in DS2_PARALYSIS]
    gone += [mons_resref(p) for p in DS2_PARALYSIS_MONS] + [cond_res(c, True) for c in DS2_PARALYSIS if c in DS2_SCRIPT_COND]
    return [buff(162, 0, timing=1), buff(43, 0, timing=1)] + [dict(buff(321, 0, timing=1), res=r) for r in gone]


def ds2_strength_of_one(L):
    """Strength of One 164: each party member gets the party's best Strength, no timer (exe +0x15D8). A member with
    Strength v or more casts DSSOG<v> (splprot STR >= v), which gives those below v (STR < v) Strength v; v rises, so
    the best score is the last to land."""
    return [dict(apply_if(SPLPROT_STR_GE, v, f'DSSOG{v:02d}'), tgt=TARGET_PARTY) for v in STR_RANGE]


DS2_RETURN_SPL = 'DSRETURN'


def ds2_return_to_earth(L):
    """Return to the Earth 187: an undead that fails its save vs spells is dust in 3 rounds (spell text; the exe only
    sets condition 86, and no code that reads it was found)."""
    return [dict(apply_if(SPLPROT_GENERAL_EQ, GEN_UNDEAD, DS2_RETURN_SPL), save='spells')]


def vampiric_touch(L):
    """As Life Draining, pair the damage and temporary HP on the target's single percentile roll.
    Round cumulative Nd6 probabilities so the bands still cover exactly 0..99."""
    counts = [1]
    for _ in range(max(1, L // 2)):
        counts = [sum(counts[max(0, k - 6):k]) for k in range(len(counts) + 6)]
    fx = []
    lo = 0
    for k, count in enumerate(counts):
        if count:
            hi = round(100 * sum(counts[:k + 1]) / sum(counts))
            if hi > lo:
                for e in (dmg(0, 0, k), apply_if(SPLPROT_ANY, 0, f'DSVAMP{k}')):
                    fx.append(dict(e, prob=(hi - 1, lo)))
                lo = hi
    return fx


# DSUN 0x86820 rolls 1d4, jump table 0x86930. Keep the probability bands on
# CastSpell, not SummonCreature (the unsummon copies and rerolls them, see summon).
DS2_ELEMENTALS = (422, 424, 425, 423)
# DSUN 0x86715 starts with SI=414. Neither 96 nor 106 matches the switch
# at 0x86968, so both take that default to the single spawn at 0x868CB.
# Case 81 rolls independently at 0x8683F, jump table 0x86928.
DS2_DEFAULT_SUMMON = 414  # Magma Golem
DS2_GREATER_ELEMENTALS = (426, 428, 429, 427)


def ds2_conjure(L, prefix='D2EL'):
    return rolled(4, lambda k: dict(op=146, p1=0, p2=1, timing=1, dur=0,
                                    res=f'{prefix}{L:02d}{k}', resist=NO_RESIST))


# Opcode 282 indices. The weapon marks its wielder, Shell marks its caster,
# and the adjustment marks which penalty is already in force (dscombat.shell_blocks).
SHELL_WEAPON, SHELL, SHELL_PENALTY = 24, 25, 26  # IE_SCRIPTINGSTATE25..27 (180..182)
SHELL_BONUSES = range(1, 5)  # DS2 item record +0x16


def shell_subs():
    out = {}
    for bonus in SHELL_BONUSES:
        for attacker in (False, True):
            code = bonus + (4 if attacker else 0)
            fx = [buff(282, ROUND, code, SHELL_PENALTY), buff(73, ROUND, -bonus)]
            if attacker:
                fx.append(buff(54, ROUND, -bonus))
            out[f'D2AMS{code}'] = fx
    out['D2AMS0'] = [dict(buff(321, 0, timing=1), res=r) for r in out]
    return out


def ds2_subs():
    """{resref: [effect]} of DS2 spell sub-spells cast by opcodes 146 and 326."""
    out = {DS2_RETURN_SPL: [dmg(0, 0, 10000, timing=4, delay=3 * ROUND)],
           'D2BLOOD': [hp(2, 6, 0)],
           'D2PARAL': rolled(4, lambda k: cond(109, k * ROUND, None))}
    out.update(shell_subs())
    out['D2ABJURE'] = [buff(68, 0, timing=1)]  # splprot 68: summoned creatures only
    # Spend the cloak on its wearer at cast time, even if the hitter saves.
    out['D2FRIGHT'] = [on_caster(dict(buff(321, 0, timing=1), res='DSSP169')), cond(24, 3 * ROUND)]
    out['D2END198'] = [on_caster(dict(buff(321, 0, timing=1), res='DSSP198'))]
    # Replace only the last pulse, leaving an independent Protection from Evil intact.
    out['D2WARD'] = [dict(buff(321, 0, timing=1), res='D2WARD')] + [
        dict(e, dur=ROUND) for e in protection_from_evil(1)]
    out['D2SUNRAY'] = [dmg(8, 6, save='spells')]
    for k in range(1, 6 * (DS2_MAX_LEVEL // 2) + 1):
        out[f'DSVAMP{k}'] = [on_caster(buff(18, TURN, p1=k))]  # 0x862C0: 600 DS2 ticks
    for L in range(1, DS2_MAX_LEVEL + 1):
        out[f'D2CRMB{L}'] = [dmg(L, 6)]
        for prefix, choices in (('D2EL', DS2_ELEMENTALS), ('D2GE', DS2_GREATER_ELEMENTALS)):
            for k, oid in enumerate(choices, 1):
                out[f'{prefix}{L:02d}{k}'] = [summon_fx(oid, L * TURN)]
        for ally, by in ((True, 1), (False, -1)):
            out[ds2_prayer_sub(ally, L)] = [buff(op, L * ROUND, p1=by) for op in (54, *range(33, 38))]
    for v in STR_RANGE:
        out[f'DSSOG{v:02d}'] = [dict(apply_if(SPLPROT_STR_LT, v, f'DSSOS{v:02d}'), tgt=TARGET_PARTY)]
        out[f'DSSOS{v:02d}'] = [buff(44, FIGHT, p1=v, p2=1)]
    return out


# DS2 SPIN id (extract/ds2/records/spells.json = RESOURCE.GFF DATA record + 1): every spell of DS2's creature sets
# (DS2.EXE, creature_spells.CastRules('ds2')) but Wall of Ash 115 (level 10, never memorised). Type and level as
# DS2.EXE's level bounds; range, dice, save and element from spell-catalogue-ds2.md (task ds2-spell-spl).
# Conditions (task ds2-spell-effects): the record's effect byte (catalogue `eff`, DS2_EFF) names a condition in
# DS2.EXE's name table (ds2_condition_name); durations from the record (n d s + per level, average of the dice);
# a spell whose duration grows with the level is `levelled`.
# Plus the roster preservers' spellbooks (CHARSAVE.GFF SPST, gemrb/pregens/parties_ds2.txt `spells`; task
# ds2-roster-spells-records), which list spells no creature set does.
DS2_ROSTER_BOOK = {1, 4, 9, 12, 14, 17, 18, 23, 25, 28, 30}
# The default party's cleric Terrannus's level-1 book, DS2 SPIN 116-127 (every level-1 priest spell): the USE capture
# ds2-gog-2026-12-04/dsun_016 shows their 12 icons. CHARSAVE.GFF stores no priest book (his SPST is all 0; task
# ds2-default-party-priest-books). His levels 2-4 and druid Thy'rokh's levels 1-3: the USE pages ds2-gog-2026-12-12
# dsun_023-026 and dsun_033-035 (task ds2-default-party-priest-books-higher; parties_ds2.txt holds each book).
DS2_PARTY_BOOK = set(range(116, 128)) | {
    128, 129, 130, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142,
    145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165,
    170, 174, 187, 189}
# Spells no creature set or book lists, that a script casts on who sets off a trap (MISSILE, actions.ds2_missile): the
# door wards of air and water (GPL 137@0x01d9), the gate of air (GPL 125@0x010f); task ds2-ward-door-water-air
DS2_TRAP_SPELLS = {144, 173}
# DSUN.EXE 0x62b45 tests the class mask against 41f1:07d3[SPIN-1]. Priest levels 1-7
# (DS:0661) span SPIN 116..231. Keep the bytes in SPIN order, checked against the install below.
DS2_SPHERES = bytes.fromhex("""
    3030303030300230 3030303030303001 3003300430303004 04303001010a0530
    3030303004303030 3004303030023002 3030200820200220 2008030420080420
    2004042001212102 080a010402080a20 200120040102200a 2020010204200420
    200a052008200104 0208200402202001 25202020
""")
DS2_PRIEST_BOOK = dict(enumerate(DS2_SPHERES, 116))
DS2_SPELLS = {
    # Charged items. DS2 SPIN 85 has 2d8+1 fire damage even on a successful save vs death.
    73: ('Disintegrate', WIZARD, 6, 0, True, lambda L: [dmg(0, 0, 10000, save='spells', half=False)]),
    82: ('Conjure Greater Elemental', WIZARD, 7, 90, True, lambda L: ds2_conjure(L, 'D2GE')),
    85: ('Finger of Death', WIZARD, 7, 240, False,
         lambda L: [dmg(0, 0, 10000, save='spells', half=False), dmg(2, 8, 1, 'fire')]),
    97: ('Monster Summoning VI', WIZARD, 8, 960, True, lambda L: [summon_fx(DS2_DEFAULT_SUMMON, (7 + L) * ROUND)]),
    100: ('Power Word Blind', WIZARD, 8, 0, True, lambda L: [cond(74, 0, None, timing=1)]),
    107: ('Monster Summoning VII', WIZARD, 9, 1080, True, lambda L: [summon_fx(DS2_DEFAULT_SUMMON, (8 + L) * ROUND)]),
    1: ('Armor', WIZARD, 1, -2, False, lambda L: [buff(0, HOUR, p1=6, p2=16)]),   # AC 6 (DS2: 8+L charges; 1 hour)
    # persons only: the Dark Sun boxed set (PDF p92) "all PC races except thri-kreen, plus the belgoi" (PHB
    # p263). fx_set_charmed_state skips a target whose GENERAL is not param1: HUMANOID, which actors.cre_general
    # sets for DS2 races 1-7 (charrec +0x12, DS1's PC codes; 8 thri-kreen, 9+ monsters).
    3: ('Charm Person', WIZARD, 1, 1440, False, lambda L: [cond(5, FIGHT, p1=GEN_HUMANOID)]),
    4: ('Chill Touch', WIZARD, 1, -2, False, lambda L: [dmg(1, 4, save='spells')]),       # roster book
    12: WALL_OF_FOG,
    14: ('Detect Invisibility', WIZARD, 2, -1, True, lambda L: [buff(193, 5 * L * ROUND)]),  # roster book
    17: ('Glitterdust', WIZARD, 2, 0, True, lambda L: [cond(74, (2 + L) * ROUND)]),       # blind 1d4+L rounds
    18: ('Invisibility', WIZARD, 2, -2, False, lambda L: [buff(20, HOUR)]),   # DS2: 1 charge; until it attacks (op 20 type 0)
    23: ('Stinking Cloud', WIZARD, 2, 90, False, same(23)),                               # roster book
    30: ('Haste', WIZARD, 3, 180, True, lambda L: [buff(16, (3 + L) * ROUND)]),           # any side in the area
    8: ('Grease', WIZARD, 1, 120, False, lambda L: stuck(ROUND)),                         # cannot move a round
    9: ('Magic Missile', WIZARD, 1, 720, True, same(9)),
    13: ('Blur', WIZARD, 2, -1, True, lambda L: [buff(0, (3 + L) * ROUND, p1=2)]),        # -2 to be hit
    25: ('Web', WIZARD, 2, 0, False, lambda L: stuck(FIGHT, sb=-2)),                      # save -2, the fight
    28: ('Fireball', WIZARD, 3, 120, True, same(28)),
    29: ('Flaming Arrow', WIZARD, 3, 90, False, lambda L: [dmg(5, 6, kind='fire')]),
    33: ('Lightning Bolt', WIZARD, 3, 400, True, same(33)),
    34: ('Minute Meteors', WIZARD, 3, 840, True, lambda L: [dmg(L, 4, kind='fire')]),
    37: ('Slow', WIZARD, 3, 200, True, lambda L: ds2_slow((3 + L) * ROUND)),           # area 160
    40: ('Charm Monster', WIZARD, 4, 180, False, lambda L: [cond(5, FIGHT)]),
    43: ('Fire Shield', WIZARD, 4, -1, True,
         lambda L: SPELLS[45][5](L) + [dict(buff(232, (2 + L) * ROUND, p1=1), res='DSFIRE43')]),
    44: ('Ice Storm', WIZARD, 4, 0, False, same(46)),
    54: ('Pebble to Boulder', WIZARD, 4, 50, False, same(54)),
    59: ('Cone of Cold', WIZARD, 5, 0, True, same(59)),
    63: ('Feeblemind', WIZARD, 5, 0, False, lambda L: [cond(76, 0, timing=1)]),          # until cured
    64: ('Hold Monster', WIZARD, 5, 0, True, lambda L: [cond(175, L * ROUND)]),          # hold, 1 round/level
    69: ('Anti Magic Shell', WIZARD, 6, 1, True, lambda L: [buff(282, L * TURN, 1, SHELL)]),
    70: ('Chain Lightning', WIZARD, 6, 480, True,     # DS2 target 6: a cone of 40 a level (no chain)
         lambda L: [dmg(L, 6, kind='electricity', save='spells')]),
    74: ('Globe of Invulnerability', WIZARD, 6, -1, True,   # spells of level 1-4 (opcode 102 per level)
         lambda L: [buff(102, L * ROUND, p1=lv) for lv in range(1, 5)]),
    76: ('Improved Slow', WIZARD, 6, 1080, True, lambda L: [cond(40, (1 + L) * ROUND)]),   # one target (wall shape)
    # DSUN.EXE 0x65B13: Berserk (102) stores HP, adds Can't Cast (68) and doubles HP.
    81: ("Tenser's Transformation", WIZARD, 6, -1, True,
         lambda L: [buff(18, L * ROUND, 200, 2), buff(38, L * ROUND)]),
    84: ('Delayed Blast Fireball', WIZARD, 7, 1200, True, lambda L: [dmg(L, 6, L, kind='fire', save='spells')]),
    # RESOURCE.GFF says the whole party, broken by attacking. Ordinary invisibility as for 18.
    87: ('Mass Invisibility', WIZARD, 7, 0, False, lambda L: [dict(buff(20, HOUR), tgt=TARGET_PARTY)]),
    # Condition 70 uses DSCA070's hold. Opcode 134 would permanently eject a PC.
    91: ('Prismatic Spray', WIZARD, 7, 0, True,       # timer 0 expires at the round poll, approximated by one round
         lambda L: [dmg(1, 4), *ds2_stone(ROUND)]),
    94: ('Incendiary Cloud', WIZARD, 8, 360, False,   # a cloud of 80: 1d4 fire each round for 5d2 rounds
         lambda L: [dmg(1, 4, kind='fire', save='spells')]),
    101: ('Prismatic Wall', WIZARD, 8, 120, True,     # a wall of 1 + 160/level for L turns: Petrified
           lambda L: ds2_stone(L * TURN)),
    105: ('Level Drain', WIZARD, 9, -2, False, lambda L: [cond(216, 0, None, p1=2, timing=1)]),   # 2 levels (2e)
    106: ('Meteor Swarm', WIZARD, 9, 480, False, lambda L: [dmg(10, 4, kind='fire', save='spells')]),
    116: ('Bless', PRIEST, 1, 180, False, bless),                                         # allies in the area
    119: ('Cause Light Wounds', PRIEST, 1, -2, False, same(73)),
    120: ('Entangle', PRIEST, 1, 200, False, lambda L: stuck(ROUND)),                     # cannot move a round
    122: ('Magic Stone', PRIEST, 1, 360, False, lambda L: [dmg(1, 4, kind='crushing')]),
    # the rest of the default party's cleric Terrannus's level-1 book (DS2_PARTY_BOOK): as DS1's spell of the name
    # (SPELLS 71-80; 71, 75, 77, 78, 80 are added below, so written out here; selftest checks they match)
    117: ('Curse', PRIEST, 1, 180, False, lambda L: curse(6 * ROUND, None)),            # enemies in the area, no save
    118: ('Cure Light Wounds', PRIEST, 1, -2, False, same(72)),
    121: ('Invisibility to Undead', PRIEST, 1, -2, False, invisible_to_undead),   # DS2 cond 54, 6 rounds
    123: ('Protection from Evil', PRIEST, 1, -2, True, protection_from_evil),     # DS2 cond 75, 3 rounds a level
    124: ('Remove Fear', PRIEST, 1, 30, False, lambda L: [buff(161, 0, timing=1)]),     # ends Afraid (Cause Fear)
    125: ('Cause Fear', PRIEST, 1, 30, True, same(79)),                # Afraid L rounds
    126: ('Sanctuary', PRIEST, 1, -2, True, lambda L: [buff(153, (2 + L) * ROUND)]),   # 2d1+L rounds; DS2 only
    127: ('Shillelagh', PRIEST, 1, -1, True, lambda L: shillelagh(L, DS2_SHILLELAGH_ITM)),   # 4 + L rounds, DI06975
    # the default party's level 2-4 priest books (DS2_PARTY_BOOK, ds2-default-party-priest-books-higher): DS1's
    # spell of the name where DS1 has one, else the DS2 exe's handler, the record or the spell text (ds2-level2-4-
    # priest-spell-effects; the functions above)
    128: ('Aid', PRIEST, 2, -2, True, ds2_aid),                        # Blessed + 1d8 HP, 1 + L rounds
    # min(target's missing HP, caster's HP - 5) moves to the target (exe +0x21EA): Lend Health's own rule
    129: ('Altruism', PRIEST, 2, -2, False, lambda L: PSIONICS[157][5](L)),
    130: ('Barkskin', PRIEST, 2, -2, True, ds2_barkskin),              # AC 6 - L / 4, saves +1
    132: ('Charm Mammal', PRIEST, 2, 200, False, lambda L: [cond(5, FIGHT)]),          # as Charm Monster
    133: ('Dustdevil', PRIEST, 2, 90, True, lambda L: [summon_fx(DS2_DUST_DEVIL, 2 * L * ROUND)]),   # an ally
    134: ('Find Traps', PRIEST, 2, -1, False, ds2_find_traps),         # 3 turns
    135: ('Flame Blade', PRIEST, 2, -1, True, lambda L: conjured(DS2_FLAME_BLADE_ITM, 4 + L)),   # RDFF 6976
    # Hesitating: initiative 4 later (exe 0x85963); GemRB: weapon speed and casting time 4 slower, L rounds
    136: ('Hesitation', PRIEST, 2, 90, True,
          lambda L: [cond(190, L * ROUND, p1=-4), cond(189, L * ROUND, p1=-4)]),
    137: ('Hold Person', PRIEST, 2, 200, True, same(87)),
    138: ('Music of the Spheres', PRIEST, 2, 150, True, ds2_music),    # Entranced: cannot target the priest
    139: ('Resist Fire', PRIEST, 2, -2, True, lambda L: [buff(30, L * ROUND, p1=50)]),    # fire halved
    140: ('Resist Cold', PRIEST, 2, -2, True, lambda L: [buff(28, L * ROUND, p1=50)]),    # cold halved
    142: ('Spiritual Hammer', PRIEST, 2, -1, True, lambda L: conjured(DS2_SPIRIT_HAMMER_ITM, 3 + L)),
    145: ('Bramblestaff', PRIEST, 3, 0, True, lambda L: conjured(DS2_BRAMBLESTAFF_ITM, 10 * L)),   # L turns
    146: ('Create Smoke', PRIEST, 3, 120, False, lambda L: [cond(74, 4 * ROUND, 'poison')]),   # Blind 4 rounds
    147: ('Cure Blindness', PRIEST, 3, -2, False, same(95)),
    148: ('Cause Blindness', PRIEST, 3, -2, False, same(96)),
    149: ('Cure Disease', PRIEST, 3, -2, False, same(97)),
    150: ('Cause Disease', PRIEST, 3, -2, False, same(98)),
    # AC at worst 5 - (level - 5) / 3 (exe 0x85BE6), 5 rounds a level; worn armour that is better counts instead
    153: ('Magic Vestment', PRIEST, 3, -1, True,
          lambda L: [buff(0, 5 * L * ROUND, p1=5 - max(0, L - 5) // 3, p2=16)]),
    # Protected vs Life Drain: one charge (exe 0x84DD2 spends it); GemRB's immunity to level drain (216) has no
    # charges, so an hour, as the port's other one-charge conditions
    154: ('Negative Plane Protection', PRIEST, 3, -2, False, lambda L: [buff(101, HOUR, p2=216)]),
    # Lowered Movement, no save, no timer; the exe's value is not traced: a tenth of the speed (2e PHB: movement
    # rate 1 through the thicket), on those in the area when it is cast
    155: ('Plant Growth', PRIEST, 3, 160, True, lambda L: [cond(176, FIGHT, None, p1=10, p2=2)]),
    156: ('Prayer', PRIEST, 3, 20, True, ds2_prayer),                  # +1 the priest's side, -1 the other
    157: ('Protection from Fire', PRIEST, 3, -2, True, lambda L: [buff(30, L * TURN, p1=50)]),   # as Resist Fire
    158: ('Remove Curse', PRIEST, 3, -2, False, ds2_remove_curse),
    160: ('Remove Paralysis', PRIEST, 3, 0, False, ds2_remove_paralysis),   # allies in the area
    # spell text: save or 1d10 and Blind 1d6 rounds (the record has no dice); its cone is 1/16 cell: one target
    161: ('Sand Spray', PRIEST, 3, -2, False,
          lambda L: [dmg(1, 10, save='spells', half=False), cond(74, 3 * ROUND)]),
    # movement 2/3 (exe +0x1658) for 3d4 + L turns, 2d4 (spell text) once; save negates
    162: ('Spike Growth', PRIEST, 3, 720, True,
          lambda L: [dmg(2, 4, kind='slashing', save='spells', half=False), cond(176, (7 + L) * TURN, p1=67, p2=2)]),
    163: ('Stone Shape', PRIEST, 3, -2, False,                         # a great axe for the pack, to keep
          lambda L: [dict(buff(122, 0, p1=1, timing=1), res=DS2_STONE_SHAPE_ITM)]),
    164: ('Strength of One', PRIEST, 3, 120, False, ds2_strength_of_one),   # the party's best Strength
    165: ('Summon Insects', PRIEST, 3, 90, True,                       # record: 4d1, Can't Cast L rounds, save
          lambda L: [dmg(4, 1, save='spells', half=False), cond(38, L * ROUND)]),
    170: ('Condense', PRIEST, 4, 200, False, lambda L: [dmg(3, 6, kind='crushing')]),   # 3d6, no save
    # a field for 12 + L rounds (exe template 33); spell text: enemies cannot see, so Blind while in it. That it
    # stops missiles is not ported
    174: ('Dust Cloud', PRIEST, 4, 180, True, lambda L: [cond(74, MIN_ROUND, None)]),
    187: ('Return to Earth', PRIEST, 4, 0, True, ds2_return_to_earth),      # undead, save or dust in 3 rounds
    131: ('Channel Stench', PRIEST, 2, 0, False, lambda L: no_attacks(MIN_ROUND, 'poison')),   # cone
    141: ('Silence 15 Feet', PRIEST, 2, 1440, True, lambda L: [buff(38, 2 * L * ROUND)]),   # no save, area 60
    143: ('Steal Breath', PRIEST, 2, 1440, False, lambda L: [buff(38, 3 * ROUND)]),         # can't cast, no save
    151: ('Dispel Magic', PRIEST, 3, 180, False, lambda L: [buff(58, 0, timing=1)]),         # area 120
    152: ('Heat Exhaustion', PRIEST, 3, 150, False, lambda L: curse(MIN_ROUND)),
    159: ('Bestow Curse', PRIEST, 3, -2, True, lambda L: curse(L * TURN)),
    171: ('Cure Serious Wounds', PRIEST, 4, -2, False, lambda L: [hp(2, 8, 1)]),          # 3-17 (spell text)
    172: ('Cause Serious Wounds', PRIEST, 4, -2, False, lambda L: [dmg(2, 9)]),
    # DS2_TRAP_SPELLS. Air Lens: the record has no dice (handler-defined); the spell text is "twice for 2d6". As a
    # trap both rays hit at once. The priest's own casting (the lens in the hand, RDFF 6980) is not ported
    144: ('Air Lens', PRIEST, 3, 0, False, lambda L: [dmg(2, 6), dmg(2, 6)]),
    # 2d6 + 1 a level; the door's MISSILE is the only cast, and its digits (1115172) give level 15
    173: ('Dehydrate', PRIEST, 4, -2, False, lambda L: DS2_RECORD_CASTS[173]()),
    181: ('Produce Fire', PRIEST, 4, 120, False, lambda L: [dmg(1, 4, kind='fire')]),
    189: ('Thorns of Binding', PRIEST, 4, 30, True,   # bound (held) 1+2L rounds and 1d4 if the save fails
          lambda L: [dmg(1, 4, save='spells', half=False), cond(175, (1 + 2 * L) * ROUND)]),
    195: ('Cure Critical Wounds', PRIEST, 5, -2, False, lambda L: [hp(3, 8, 3)]),         # 6-27 (spell text)
    199: ('Flame Strike', PRIEST, 5, 180, False, same(132)),
    209: ('Blade Barrier', PRIEST, 6, 90, True,      # a wall of 240 for 3 rounds a level: 8d8 each round
          lambda L: [dmg(8, 8, kind='slashing', save='spells')]),
    211: ('Heal', PRIEST, 6, -2, False, lambda L: [hp(0, 0, 999), *cure_disease()]),   # all HP, disease
    212: ('Harm', PRIEST, 6, -2, False,   # all but 1d4 HP, and a disease (DS1 Cause Disease's)
          lambda L: [hp(1, 4, 0, set_hp=True), disease(None)]),
    223: ('Firestorm', PRIEST, 7, 1920, True,        # a wall of 10 + 80/level, one pass
          lambda L: [dmg(2, 8, L, kind='fire', save='spells')]),
    229: ('Symbol of Hopelessness', PRIEST, 7, 28, False, lambda L: no_attacks(45 * ROUND, 'spells')),  # 3d4 turns
    230: ('Symbol of Pain', PRIEST, 7, -2, False, lambda L: [cond(74, 66 * ROUND)]),   # condition 10 Blind, 2d10 turns
    231: ('Symbol of Persuasion', PRIEST, 7, -2, False, lambda L: [cond(5, 15 * ROUND)]),   # Charmed 1d4 turns
    # Higher priest pages. DS2 SPIN and template approximations in creature-spell-sets.md.
    177: ('Lungs of Water', PRIEST, 4, 60, False,
          lambda L: [cond(10, 4 * ROUND, p1=-4)]),
    178: ('Magma Blade', PRIEST, 4, -1, False,
          lambda L: conjured('DI06979', FIGHT // ROUND)),
    182: ('Quench Fire', PRIEST, 4, 120, True,
          lambda L: cond_spls()[cond_res(19, False)]),
    185: ('Protection from Weather', PRIEST, 4, -2, True,
          lambda L: [buff(459, 6 * L * TURN, p1=6, p2=WEATHER_SCHOOL)]),
    186: ('Intensification of Weather', PRIEST, 4, -2, True,
          lambda L: [cond(459, 6 * L * TURN, p1=-20, p2=WEATHER_SCHOOL)]),
    188: ('Soothe', PRIEST, 4, -2, False,
          lambda L: [hp(0, 0, 1), buff(54, ROUND, p1=-1)]),
    194: ('Crumble', PRIEST, 5, 0, True,
          lambda L: [apply_if(SPLPROT_GENERAL_EQ, GEN_UNDEAD, f'D2CRMB{L}')]),
    202: ('Rainbow', PRIEST, 5, -1, True,
          lambda L: conjured('DI06981', L)),
    206: ('Sandstorm', PRIEST, 5, 180, True,
          lambda L: [dict(dmg(2, 6, kind='crushing', save='spells'), sb=5)]),
    207: ('Spike Stones', PRIEST, 5, 90, True,
          lambda L: [dmg(1, 4, kind='slashing')]),
    210: ('Fire Seeds', PRIEST, 6, 480, False,
          lambda L: [dmg(2, 8, kind='fire', save='spells') for _ in range(4)]),
    213: ('Heartseeker', PRIEST, 6, -2, False,
          lambda L: [dict(buff(122, 0, p1=1, timing=1), res='DI06982')]),
    214: ('Sunstroke', PRIEST, 6, 0, True,
          lambda L: [cond(175, 4 * ROUND)] + [
              dmg(1, 4, save='spells', half=False, timing=4, delay=r * ROUND) for r in range(1, 5)]),
    215: ('Wall of Thorns', PRIEST, 6, 240, True,
          lambda L: [dmg(8, 1, kind='slashing')]),
    216: ('Waters of Life', PRIEST, 6, 0, False,
          lambda L: PSIONICS[157][5](L)),
    217: ('Confusion', PRIEST, 7, 240, True,
          lambda L: [buff(128, L * TURN)]),
    218: ('Conjure Greater Air Elemental', PRIEST, 7, 90, True,
          lambda L: [summon_fx(DS2_SUMMONS[190], L * TURN)]),
    219: ('Conjure Greater Fire Elemental', PRIEST, 7, 90, True,
          lambda L: [summon_fx(DS2_SUMMONS[191], L * TURN)]),
    220: ('Conjure Greater Earth Elemental', PRIEST, 7, 90, True,
          lambda L: [summon_fx(DS2_SUMMONS[192], L * TURN)]),
    221: ('Conjure Greater Water Elemental', PRIEST, 7, 90, True,
          lambda L: [summon_fx(DS2_SUMMONS[193], L * TURN)]),
    222: ('Creeping Doom', PRIEST, 7, 960, True,
          lambda L: [dmg(0, 0, 1000, 'slashing')]),
    224: ('Glass Storm', PRIEST, 7, 120, True,
          lambda L: [dmg(2, 8, kind='slashing'), buff(74, L * ROUND)]),
    225: ('Restore', PRIEST, 7, -2, False,
          lambda L: [buff(224, 0, timing=1), buff(11, 0, timing=1)]),
    226: ('Energy Drain', PRIEST, 7, -2, False,
          lambda L: [buff(216, 0, p1=1, timing=1)]),
    227: ('Scirocco', PRIEST, 7, 1, True,
          lambda L: [dmg(2, 10, kind='fire')]),
    228: ('Sunray', PRIEST, 7, 0, True,
          lambda L: [cond(74, 7 * ROUND), apply_if(SPLPROT_GENERAL_EQ, GEN_UNDEAD, 'D2SUNRAY')]),
}
# DS2 record effect byte (catalogue `eff`) of the conditions ported above: DS2.EXE names it (ds2_condition_name)
DS2_EFF = {1: 5, 3: 20, 8: 66, 13: 13, 14: 25, 17: 10, 18: 53, 25: 66, 30: 42, 40: 20, 43: 38, 69: 4, 74: 55, 81: 102, 87: 53, 91: 70,
           100: 10,
           101: 70, 105: 59, 116: 9, 120: 66, 131: 65, 141: 68, 143: 68, 152: 22, 159: 22, 189: 16, 229: 65,
           230: 10, 231: 20, 23: 65, 37: 91, 63: 37, 64: 69, 76: 52,
           # the party book: Cursed, Invisible to Undead, Protected vs Evil (121 and 123 not ported), Afraid removed
           # (-35) and set, Sanctuary
           117: 22, 121: 54, 123: 75, 124: -35, 125: 35, 126: 87,
           # the level 2-4 party books (ported or not, as 121 and 123)
           128: 9, 130: 6, 132: 20, 134: 26, 136: 112, 137: 69, 138: 33, 139: 77, 140: 73, 146: 10, 147: -10,
           148: 10, 149: -27, 150: 27, 153: 104, 154: 79, 155: 83, 156: 72, 157: 77, 161: 10, 162: 83, 164: 99,
           165: 68, 187: 86,
           177: 100, 185: 80, 186: 107, 188: 34, 206: 78, 214: 101, 217: 21, 224: 10, 225: -71, 226: 59, 228: 10}
DS2_CONDITION_NAMES, DS2_CONDITION_FIRST, DS2_CONDITION_SIZE = 0x41A8F, 1, 31   # DS2 DSUN.EXE: 'Acid' is code 1


def rolled(sides, make):
    """1d`sides` of a value an opcode cannot dice (Strength): one copy of make(k) per face k, each in its own
    band of GemRB's 0-99 effect roll (one roll per target's queue, so exactly one copy applies)."""
    return [dict(make(k), prob=(100 * k // sides - 1, 100 * (k - 1) // sides)) for k in range(1, sides + 1)]


# DS2 conditions the scripts put on, test and take off (REQUEST 23 ADD_CONDITION, 24 HAS_CONDITION, 40
# REMOVE_CONDITION; task ds2-request-conditions). code: (effects of the add SPL DSCA<code>, cure opcodes of the
# remove SPL DSCR<code>, the GemRB state bit (ie_stats.h) HAS_CONDITION tests, or None). The remove SPL also
# clears the add SPL's own effects (opcode 321 RemoveEffectsByResource), so a script's Slowed (no IE cure opcode)
# comes off too. No save: a script's condition always lands. No timer either: the callback (ovr35+0x2057) always
# passes duration -9999 and magnitude 0 (REQUEST's b is the second creature, the source), and ovr24+0x16F6 then sets
# no timer but 15 charges (-9999's low byte 0xF1, negated). Only some conditions spend one: Acid and Poisoned one a
# combat turn (ovr26+0x789), Brave one per use; the others last until something takes them off. So GPL 99's
# "everlasting tomb" holds until cured, poison runs 15 rounds (1 HP each: the port's), fear lasts the fight as the
# -9999 spells do (FIGHT), and the buffs an hour (longer than any fight).
RPD_ROUNDS = 4          # opcode 25 mode: p1 HP each round (GemRB opcode_params.h)
BLINK_OP = 0x1B1        # IWD2's Blink; gemrb/override/effects.ids (BG2's) names it for the darksun game type
TRANSFER_HP_OP = 0x1B2  # PST's TransferHP (PSTOpcodes fx_transfer_hp), named the same way: Lend Health
DS2_NO_TIMER_CHARGES = 15
STONE_STATE = 152


def ds2_stone(seconds):
    # Same save and lifetime for the hold and its identifier. At combat end
    # require both, since protection from paralysis can block opcode 109.
    hold = cond(109, seconds) if seconds else buff(109, 0, timing=1)
    return [hold, dict(hold, op=STATE_SET_OP, p2=STONE_STATE, special=1)]


DS2_SCRIPT_COND = {
    # Acid (GPL 89's poisoned soup) and Burning: 2d4 acid / 2d4 fire at each combat turn of the creature (ovr26+0x5C4,
    # +0x61D), nothing outside a fight. GemRB has no combat turns, and 15 rounds of it in real time would kill the
    # taster, whom DS2 leaves unhurt until the next fight: one turn's damage, once. No IE state, nothing lasting
    1: ([dmg(2, 4, kind='acid')], [], None),
    18: ([buff(161, 0, timing=1), buff(101, HOUR, p2=24)], [], None),       # Brave: fear off, immune an hour
    35: ([cond(24, FIGHT, None)], [161], 0x4),                              # Afraid: panic; STATE_PANIC
    37: ([cond(76, 0, None, timing=1)], [77], 0x100000),                    # Feebleminded; STATE_FEEBLE
    # Paralyzed: opcode 109 (STATE_HELPLESS; 175 sets only IE_HELD, which StateCheck cannot see)
    69: ([cond(109, 0, None, timing=1)], [162], 0x20),
    # Petrified: held as 69 (STATE_HELPLESS), not opcode 134: GemRB's petrification takes a PC out of the party
    # (LeaveParty, a died trigger, the death window when all are stone), and GPL 99 frees its member later.
    # HAS_CONDITION 70 is then true for a 69 hold too; DSCR070 takes off only DSCA070's own hold (321)
    70: (ds2_stone(0), [], 0x20),
    71: ([cond(25, DS2_NO_TIMER_CHARGES * ROUND, None, p1=1, p2=RPD_ROUNDS)], [11], 0x4000),   # Poisoned; STATE_POISONED
    # Slowed; STATE_SLOWED. A day, not timing 1: fx_set_slowed_state returns FX_PERMANENT, and an instant
    # permanent one sets the state on the modified stats only, so it never showed (no actor got slowed)
    91: (ds2_slow(24 * HOUR, None), [], 0x10000),
    19: ([dmg(2, 4, kind='fire')], [], None),                               # Burning (GPL 89, 162, 184): see Acid
    # Strength (GPL 184's tome, "suddenly feels much stronger"): + 1d6 for an hour, as DS1's Strength gain
    # (Adrenalin Control 149, opcode 44 rolled); no IE state. DS2.EXE adds the magnitude (0 from a script) to STR,
    # so its tome does nothing; the port keeps what the text promises
    98: (rolled(6, lambda k: buff(44, HOUR, p1=k)), [], None),
    # Immune to Missiles (GPL 164 on itself): Inertial Barrier's opcode 83 against every ranged weapon's projectile
    47: ([buff(83, HOUR, p2=WEAPON_PRO[1])], [], None),
    # Blinking (GPL 164): GemRB's Blink (IWDOpcodes fx_blink, opcode 433 = BLINK_OP in our effects.ids):
    # pulsing translucence and ETHEREALNESS 50 (Actor.cpp reads it & 0x64: 32% of attacks on it miss); p2 = 1
    # skips the 20 << 8 for its own misses, since the stat caps at 255 (seen) and 255 & 0x64 missed every attack
    11: ([buff(BLINK_OP, HOUR, p2=1)], [], None),
}
# Adrenalin Control 2 (GPL 122/236, Player1 after "protect me from your friends!"): DS2.EXE's only code for it adds the
# magnitude to STR (ovr28+0x1FFD), and a script's is 0: no effect, and no text says otherwise. Nothing to port
DS2_COND_NO_EFFECT = {2}
# REMOVE_CONDITION a >= 113 (GPL 165's 255) takes these off (ovr35+0x20AE): Acid, Burning, Cursed, Dancing, Life
# Drained, Low Magic Res., Petrified, Poisoned, Slowed, No Attacks, Cannot Move, Can't Cast, Cannot Use Psionics,
# Paralyzed. DSCR255: the IE cures (poison, hold, stone, level drain), the rest by the spell that gave it
DS2_AILMENTS_CODE = 255
DS2_AILMENTS = (1, 19, 22, 23, 59, 61, 70, 71, 91, 65, 66, 68, 67, 69)
DS2_AILMENT_CURES = (11, 162, 43, 224)
REMOVE_BY_RES = 321


def cond_res(code, add):
    """the SPL that puts DS2 condition `code` on (add) or takes it off."""
    return f'DSC{"A" if add else "R"}{code:03d}'


def cond_spls():
    """resref -> effects of the DS2 script condition SPLs (DS2_SCRIPT_COND)."""
    out = {}
    for code, (fx, cures, _bit) in DS2_SCRIPT_COND.items():
        out[cond_res(code, True)] = fx
        out[cond_res(code, False)] = [buff(op, 0, timing=1) for op in cures] + \
            [dict(buff(REMOVE_BY_RES, 0, timing=1), res=cond_res(code, True))]
    burn_cure = dict(buff(REMOVE_BY_RES, 0, timing=1), res='DSMN297B')
    out[cond_res(19, False)].append(burn_cure)
    # BALDUR applies these once per combat end or rest. Target 3 is
    # the party, 5 the area's nonparty actors. Death runs 2976 handlers.
    out['D2UNSTON'] = [dict(buff(REMOVE_BY_RES, 0, timing=1), res=r, tgt=3, resist=NO_RESIST)
                       for r in (cond_res(70, True), resref(91), resref(101))]
    out['D2STONE'] = [dict(apply_if(SPLPROT_SPELLSTATE, STONE_STATE, 'D2STHELD'), tgt=5, resist=NO_RESIST)]
    out['D2STHELD'] = [dict(apply_if(169, 0x20, 'D2STDEAD'), resist=NO_RESIST)]  # STATE_HELPLESS
    out['D2STDEAD'] = [dict(buff(13, 0, p2=4, timing=1), resist=NO_RESIST)]
    gone = [resref(s) for s, c in DS2_EFF.items() if c in DS2_AILMENTS]
    gone += [mons_resref(p) for p in DS2_PARALYSIS_MONS] + [cond_res(c, True) for c in DS2_AILMENTS if c in DS2_SCRIPT_COND]
    out[cond_res(DS2_AILMENTS_CODE, False)] = [buff(op, 0, timing=1) for op in DS2_AILMENT_CURES] + \
        [dict(buff(REMOVE_BY_RES, 0, timing=1), res=r) for r in gone] + [burn_cure]
    return out


# DS2 area spells (record area and targeting for the AI; pro_key applies the box dimensions). 'A' hits the
# caster's allies only, the caster too (Bless). 'O' hits everyone, any side, the caster too (Haste,
# PHB p307: "creatures" in a 40-ft cube, any side; ds2-haste-any-side, user decision 2026-12-11: the books' target
# rules). The book's 1 creature/level cap, closest to the centre first, is not ported (GemRB's area projectiles
# have no count).
DS2_AREA = {37: ('B', 160), 28: ('B', 80), 44: ('B', 80), 84: ('B', 80), 106: ('B', 120),
            100: ('B', 60),
            181: ('B', 48), 199: ('B', 20), 33: ('L', 40), 59: ('C', 40), 23: ('B', 40),
            8: ('B', 40), 17: ('B', 80), 25: ('B', 80), 120: ('B', 160), 141: ('B', 60), 151: ('B', 120),
            229: ('B', 480), 230: ('B', 120), 231: ('B', 120), 91: ('C', 40), 131: ('C', 40),
            30: ('O', 160), 116: ('A', 200), 117: ('E', 200),
            70: ('C', 40), 101: ('W', (1, 160)), 209: ('B', 120), 223: ('W', (10, 80)), 94: ('W', 160),
            # the level 2-4 priest spells (exe templates 68, 69, 71, 72, 32, 74, 33; 160 and 187 have none). Plant
            # Growth's square is 160 a level between the two points the player picks, centred here on one point
            136: ('B', 20), 138: ('E', 40), 146: ('B', 120), 155: ('B', (0, 160)), 156: ('O', 240), 160: ('A', 80),
            162: ('W', (0, 40)), 174: ('E', 120), 187: ('E', (0, 120)),
            182: ('B', 48), 188: ('O', 20), 206: ('B', 120), 207: ('W', (0, 40)), 210: ('B', 20),
            215: ('W', (40, 40)), 217: ('B', (160, 2)), 222: ('B', 80), 224: ('B', 120),
            227: ('B', (1, 10)), 228: ('B', 40)}
# DS2 walls, chain and cloud (tasks ds2-spell-walls, ds2-area-template-trace): DS2.EXE's own area templates
# (DS2_AOE_TABLE, ds2_template_shape). 'W' is a box centred on the point, the size its extent across the caster's
# facing, DS2_WALL_THICKNESS its extent along it. A wall (target 2: Prismatic Wall 101, Firestorm 223) is as long
# as its two points are apart (DS2.EXE file 0x922e8, as DS1's 8BEB:092D) and as thick as its template's fixed
# length (60, 100); the port casts at one point, so the record's area stands in for the distance. Blade Barrier
# 209 (target 2, template 82) is a circle as wide as the points are apart: radius 240 / 2. Incendiary Cloud 94
# (target 1, template 52: width 1, length 2, a quarter turn) is a box 2 x 80 across the facing, 80 along it.
# Chain Lightning 70 (template 45) is Cone of Cold's cone (5, 2).
DS2_WALL_THICKNESS = {12: 28, 101: 60, 223: 100, 94: 80, 162: 40}   # sixteenths, along the caster's facing
AREA[12] = DS2_AREA[12] = ('W', (80, 40))
DS2_WALL_THICKNESS.update({207: 60, 215: 40})
DS2_SQUARES = {27, 30, 37, 41, 57, 116, 117, 138, 151, 155, 206, 217}   # template width:length 2:2
TICKS_PER_ROUND = 15 * ROUND   # GemRB game time: 15 ticks a second
# DS2 areas that stay (DS1's fields re-give their effect each round to those in them): SPIN id: rounds at level L
# (dice averaged). GemRB: a burst explodes again every round (Delay, explosion count), a wall re-hits each of
# those in it once a round (Delay = TICKS_PER_ROUND, HasBeenHitRecently) for Delay * count ticks.
DS2_LASTING = {94: lambda L: 7, 101: lambda L: 10 * L, 131: lambda L: 3,
               209: lambda L: 3 * L, 174: lambda L: 12 + L}
DS2_LASTING.update({206: lambda L: 3 * L, 207: lambda L: 10 * (7 + L), 215: lambda L: 10 * L,
                    222: lambda L: 4 * L, 224: lambda L: 1 + L, 227: lambda L: 30, 228: lambda L: 2 + L})
# DS2 spells aimed at the caster alone (DS target 7)
DS2_SELF = {13, 14, 43, 69, 74, 81, 87, 127, 133, 134, 135, 142, 145, 153, 163, 164, 178, 202, 213}
DS2_SELF_AREA = {183, 187}   # an area around the caster
# the DS range added per caster level: the DS2 power record's byte 3 (RESOURCE.GFF 0x120E8 + 73 * (id - 1))
DS2_RANGE_PER_LEVEL = {9: 120, 17: 20, 25: 15, 28: 80, 29: 10, 33: 40, 34: 40, 44: 20, 54: 10, 59: 20, 63: 20,
                       64: 15, 70: 60, 73: 60, 76: 120, 84: 120, 87: 120, 91: 20, 100: 60, 106: 120, 146: 120, 160: 120,
                       194: 120, 214: 10, 227: 120, 228: 120}
DS2_POWER_TABLE, DS2_POWER_SIZE = 0x120E8, 73   # RESOURCE.GFF: 73-byte power records (opends extract-catalogue)


# DS1 wizard scroll spells (task ds1-scroll-spells-spl): the 18 scroll spells (RDFF 1400-1418, record quantity =
# SPIN id) no creature set lists. Durations, charges and conditions as yuan-ti reads DSUN.EXE's power records
# (SpellRules.Default.cs, Condition.cs): dice averaged, charge ("event") effects last an hour. DS condition 34
# Paralyzed is opcode 175 hold, as Hold Person. Several share DS2's effects of the same name.
HOLD_UNDEAD_OP = 185    # State:Hold2 (same fx_hold_creature as 175, but no creature is immune to it)
IDS_GENERAL, GEN_HUMANOID = 3, 1   # its match: IDS type 3 GENERAL, value HUMANOID (a DS person)
def summon(sid, L):
    """One of SUMMONED[sid] (OJFF ids, their CRE D1C<oid>) as the caster's ally for SUMMON_ROUNDS[sid](L) rounds
    (yuan-ti Battle.Effects.SummonedBy, 80F5:2687). One creature: opcode 67. Several: one opcode 146 (instant,
    the cast's caster level) per creature, picked by the cast's shared 0-99 roll (effect probability ranges),
    casting its sub-spell D1M<oid> (`summon_spl`), whose opcode 67 has the whole range. Not opcode 67 with the
    ranges directly: GemRB's unsummon (EffectQueue::CreateUnsummonEffect) copies the effect, ranges included,
    and applies it with a fresh roll, so a creature outside the new roll was never unsummoned
    (ds1-scroll-spell-scenarios: a D1C00160 still there 90 s after its 42 s)."""
    oids = SUMMONED[sid]
    if len(oids) == 1:
        return [summon_fx(oids[0], SUMMON_ROUNDS[sid](L) * ROUND)]
    n = len(oids)
    return [dict(op=146, p1=0, p2=1, timing=1, dur=0, res=summon_sub(oid), resist=NO_RESIST,
                 prob=(100 * (i + 1) // n - 1, 100 * i // n)) for i, oid in enumerate(oids)]


# effect resistance byte (0x0d) 3: dispellable, ignores magic resistance (GemRB FX_NO_RESIST_CAN_DISPEL); the
# default 1 lets the target's MR resist it
NO_RESIST = 3


def summon_fx(oid, seconds):
    """opcode 67: CRE D1C<oid> as an ally (param2 0), unsummoned after `seconds` (timing 0). NO_RESIST: GemRB's
    unsummon (EffectQueue::CreateUnsummonEffect) copies this effect's resistance onto the new creature, so with
    the default a creature with magic resistance could resist its own unsummon and stay for good
    (scroll-spell-summons-j4-flake: "Dark Spider resisted effect: UnsummonCreature", DS53 still there at 235 s)."""
    return dict(op=67, p1=0, p2=0, timing=0, dur=seconds, res=f'D1C{oid:05d}', resist=NO_RESIST)


def summon_sub(oid):
    return f'D1M{oid:05d}'


def summon_spl(sid, oid, name_ref):
    """the sub-spell of `summon`: one header per caster level 1-9 (opcode 146 mode 1 casts at the parent's
    caster level), aimed at the caster (where the creature appears), bringing D1C<oid> for the parent's rounds."""
    level = SPELLS[sid][2]
    hdr = bytearray(0x72)
    hdr[0:8] = b'SPL V1  '
    struct.pack_into('<ii', hdr, 0x08, name_ref, name_ref)
    struct.pack_into('<H', hdr, 0x1c, WIZARD)
    struct.pack_into('<I', hdr, 0x34, level)
    struct.pack_into('<H', hdr, 0x38, 1)
    exts, feats = b'', b''
    for i, lv in enumerate(range(1, MAX_LEVEL + 1)):
        ext = bytearray(0x28)
        ext[0], ext[0x0c], ext[0x0d] = 1, 5, 0                    # standard, the caster
        struct.pack_into('<H', ext, 0x02, 2)
        struct.pack_into('<HHH', ext, 0x0e, 0, lv, 0)              # range, level, cast time
        struct.pack_into('<HH', ext, 0x1e, 1, i)
        struct.pack_into('<H', ext, 0x26, 1)                       # projectile: none
        exts += bytes(ext)
        feats += feature(summon_fx(oid, SUMMON_ROUNDS[sid](lv) * ROUND), level)
    struct.pack_into('<IHIHH', hdr, 0x64, 0x72, MAX_LEVEL, 0x72 + len(exts), 0, 0)
    return bytes(hdr) + exts + feats


SUMMONED = {66: (53, 156, 160), 67: (153,)}   # SPIN id: the creatures it may bring (build_game builds their CREs)
SUMMON_ROUNDS = {66: lambda L: 4 + L, 67: lambda L: 1 + L}
SPELLS.update({
    1: DS2_SPELLS[1],                                          # Armor: AC 6 (DS: 8 hits; an hour)
    5: ('Color Spray', WIZARD, 1, 80, False, lambda L: [cond(175, 5 * ROUND)]),     # Paralyzed 2d4 rounds, cone 160
    6: ('Enlarge', WIZARD, 1, -2, True, NONE),   # DS1 Enlarged scales hide and climb only (ThiefSkills): not ported
    12: WALL_OF_FOG,
    20: ('Mirror Image', WIZARD, 2, -1, True,    # 1d4 + 1 per 3 levels images (charges)
         lambda L: [buff(119, HOUR, p1=2 + L // 3)]),
    25: ('Web', WIZARD, 2, 0, False, DS2_SPELLS[25][5]),                            # Stuck the fight, save -2
    27: ('Dispel Magic', WIZARD, 3, 200, False, DS2_SPELLS[151][5]),                # area 120
    29: ('Flame Arrow', WIZARD, 3, 90, False, DS2_SPELLS[29][5]),                   # 5d6 fire, no save
    # Paralyzed 1d4+L rounds, undead only (80F5:1CF7 target filter; flags 0x4200 are not mind, so the undead's mind
    # immunity does not apply): opcode 185, GemRB's second hold, matching GENERAL (IDS 3) UNDEAD (4), which
    # actors.cre_general sets for race 9. Not 175: actors gives the undead opcode 101 immunity to it.
    32: ('Hold Undead', WIZARD, 3, 60, True, lambda L: [cond(HOLD_UNDEAD_OP, (2 + L) * ROUND, p1=4, p2=3)]),
    34: ("Melf's Minute Meteors", WIZARD, 3, 840, True, DS2_SPELLS[34][5]),        # Ld4 fire
    39: ('Spirit Armor', WIZARD, 3, -1, True,    # AC 4 and +3 saves (CombatRules), 2 rounds a level
         lambda L: [buff(0, 2 * L * ROUND, p1=4, p2=16)] + [buff(op, 2 * L * ROUND, p1=3) for op in range(33, 38)]),
    45: ('Fire Shield', WIZARD, 4, -1, True,
         lambda L: [buff(30, (2 + L) * ROUND, p1=50), buff(28, (2 + L) * ROUND, p1=50)]),
    48: ('Minor Globe of Invulnerability', WIZARD, 4, -1, True,   # spells of level 1-3, 1+L rounds
         lambda L: [buff(102, (1 + L) * ROUND, p1=lv) for lv in range(1, 4)]),
    51: ('Rainbow Pattern', WIZARD, 4, 40, False, lambda L: [cond(175, 2 * ROUND)]),  # Paralyzed 1d3 rounds, area 120
    53: ('Stoneskin', WIZARD, 4, -2, True,       # 1d4 + 1 per 2 levels hits stopped (charges)
         lambda L: [buff(218, HOUR, p1=2 + L // 2)]),
    64: ('Hold Monster', WIZARD, 5, 0, True, DS2_SPELLS[64][5]),                    # Paralyzed L rounds
    66: ('Monster Summoning III', WIZARD, 5, 150, True, lambda L: summon(66, L)),
    67: ('Summon Shadow', WIZARD, 5, 30, True, lambda L: summon(67, L)),
    # the rest of DS1's default party's level-1 books (ds1-default-party-powers-spells: Cilla's mage 8 9 10 12,
    # cleric 70-80); no DS1 creature casts them. Catalogue range, area and duration; effects as DS2's where it has
    # the spell, else the 2e reading; NONE where the DS condition has no port yet.
    8: ('Grease', WIZARD, 1, 120, False, DS2_SPELLS[8][5]),                          # cannot move a round
    10: ('Shield', WIZARD, 1, -1, True, lambda L: [buff(0, 5 * L * ROUND, p1=4, p2=16)]),   # AC 4, 5 rounds a level
    70: ('Bless', PRIEST, 1, 180, False, bless),                                      # allies in the area
    # Curse: DS1 Cursed (12) is -1 to hit only (80F5:3849). 80F5:119C gives it no save penalty.
    71: ('Curse', PRIEST, 1, 180, False, lambda L: [cond(54, 6 * ROUND, None, p1=-1)]),   # no save
    74: ('Entangle', PRIEST, 1, 200, False, DS2_SPELLS[120][5]),                      # cannot move a round
    75: ('Invisibility to Undead', PRIEST, 1, -2, False, invisible_to_undead),        # 6 rounds (catalogue)
    76: ('Magical Stone', PRIEST, 1, 360, False, lambda L: [dmg(1, 4, kind='crushing')]),   # element bludgeoning
    77: ('Protection from Evil', PRIEST, 1, -2, True, protection_from_evil),          # 3 rounds a level
    78: ('Remove Fear', PRIEST, 1, 30, False, lambda L: [buff(161, 0, timing=1)]),   # Brave cancels Afraid
    80: ('Shillelagh', PRIEST, 1, -1, True, shillelagh),                              # 4 rounds + 1 a level
})
AREA.update({5: ('C', 160), 25: ('B', 80), 27: ('B', 120), 51: ('B', 120),
             8: ('B', 40), 70: ('A', 200), 71: ('E', 200), 74: ('B', 160)})
FIXED_CONES = {('ds1', 5), ('ds2', 2), ('ds2', 5), ('ds2', 42), ('ds2', 131)}
CONE_ANGLES = {('ds2', 131): 23}   # Channel Stench, template 67: 2 * atan2(2, 10)
SELF = {10, 20, 39, 45, 48, 66, 67, 80}   # DS1 spells aimed at the caster (DS target 7); a summons by the caster
RANGE_PER_LEVEL.update({6: 15, 25: 15, 29: 10, 34: 40, 64: 15})
HIT_FX.update({1: (None, 71), 5: (8302, 97), 6: (8309, 94), 12: (8407, 98), 20: (8309, 97), 25: (8421, 98),
               27: (8211, 98), 29: (8208, 97), 32: (8302, 96), 34: (8212, 97), 39: (None, 95), 45: (None, 96),
               48: (None, 95), 51: (8300, 96), 53: (8301, 94), 64: (8302, 96), 66: (8300, 98), 67: (8300, 97),
               8: (8411, 98), 10: (8301, 94), 70: (8301, 96), 71: (8305, 97), 74: (8308, 96), 75: (8301, 96),
               76: (8204, 97), 77: (8301, 96), 78: (8308, 98), 80: (None, 97)})   # the default party's books

# DS1 psionic powers (SPIN 139-172, pregens.py writes them as DSPS<id>.SPL innate spells; game 'psi'). Range,
# duration, area, save and element as DSUN.EXE's power records (.okf/gameplay/psionics.md, "The 34 powers";
# yuan-ti SpellRules.Default.cs, Battle.Effects.cs); no power's range grows with the level. The PSP cost, power
# check and the psionic defence are not in the SPL (tasks psionics-psp-pool, psionics-use-ui). A kept-up power
# (maintenance) lasts an hour until psionics-psp-pool drops it when the points run out.
INNATE = 4
PSIONICS = {
    # Detonate: the record's own damage is 0d1; its handler applies effect 196, shrapnel 1d10 bludgeoning (element
    # 8), no save, in an area of 40 about the target. DS1 wraps this burst to break only the primary target's item.
    139: ('Detonate', INNATE, 1, 180, False, lambda L: [dmg(1, 10, kind='crushing')]),
    140: ('Disintegrate', INNATE, 1, 150, False,     # unsaved (vs poison): 10 000 damage (80F5:0D32); 0x8200
          lambda L: [dmg(0, 0, 10000, 'magic', 'poison', half=False)]),
    141: ('Project Force', INNATE, 1, 200, False, lambda L: [dmg(1, 6, kind='crushing')]),     # no save
    142: ('Ballistic Attack', INNATE, 1, 90, False, lambda L: [dmg(1, 6, kind='crushing')]),   # no save
    143: ('Control Body', INNATE, 1, 200, False, lambda L: [cond(5, 5 * ROUND, 'poison')]),  # Charmed 5 rounds
    # Inertial Barrier: Protection from Missiles (28) stops every missile attack (80F5:14E5): opcode 83
    # (Protection:Projectile) against the one projectile every ranged weapon fires (WEAPON_PRO)
    144: ('Inertial Barrier', INNATE, 1, -1, False, lambda L: [buff(83, HOUR, p2=WEAPON_PRO[1])]),
}


def on_caster(e):
    """effect `e` on the power's user (SPL feature target 1) instead of its target."""
    return dict(e, tgt=1)


def psi_subs():
    """{resref: [effect]} of the powers' sub-spells, cast by opcode 326 from the target's queue (the caster stays
    the user, so target-1 effects land on the user): Life Draining's + k maximum HP (DSP147G<k>), Absorb
    Disease's disease for its user (DSP148G), and the port's disease (DISEASE_SPL)."""
    out = {f'DSP147G{k}': [on_caster(dict(op=18, p1=k, p2=0, timing=0, dur=HOUR, save=None))] for k in range(1, 7)}
    out['DSP148G'] = [on_caster(e) for e in DISEASE_FX]
    # Removing a recipient's Borrowed bonus must leave their own Lent penalty in place.
    out['DSPS158B'] = [buff(44, HOUR, p1=3)]
    # DSPsionics replaces a party borrower's initial bonus with a source unique to the lender.
    for loan in range(1, 7):
        out[f'DS158L{loan}'] = [buff(44, HOUR, p1=3)]
    out[DISEASE_SPL] = DISEASE_FX
    out.update(psi_defence_subs())
    return out


# Psychometabolism (145-158). The conditions as yuan-ti CombatRules.cs / Battle.Effects.cs (80F5 handlers,
# .okf/gameplay/psionics.md "Port effects"); Extra Hit Points (69) last 600 rounds as Aid's (80F5:3142).
PSIONICS.update({
    # Animal Affinity (61) / Body Weaponry (62): the natural attack's damage at least 1d10 / 2d4
    # (Battle.Attacks.cs). The SPL only marks its user (opcode 282, SCRIPTINGSTATE23 = the fistweap.2da row); while
    # it is up, DSPsionics.py sets the FistStat stat (gemrb.ini), so SetupFist itself picks the fist item with
    # those dice (pregens.write_fists). A fist item by opcode 143 does not hold (psionics.md "Port effects",
    # scenarios psionics_natural_attack_dice, psionics_fist_slot_reset)
    145: ('Animal Affinity', INNATE, 1, -1, False, lambda L: [buff(282, HOUR, p1=1, p2=22)]),
    # Prot Energy (37) stops fire, cold, electricity and magic damage: 100% resistance to each
    146: ('Energy Containment', INNATE, 1, -1, False,
          lambda L: [buff(op, HOUR, p1=100) for op in (28, 29, 30, 31)]),
    # 1d6 damage; the user gains Extra Hit Points (69) as many (80F5:316E). `rolled` damage k in band k of the
    # target's one roll, and in the same band opcode 326 casts DSP147G<k> (psi_subs), whose effect lands on the
    # user (target 1): + k maximum HP, the same k
    147: ('Life Draining', INNATE, 1, -2, False,
          lambda L: rolled(6, lambda k: dmg(0, 0, k)) + rolled(6, lambda k: apply_if(SPLPROT_ANY, 0, f'DSP147G{k}'))),
    # the user takes the target's disease (326 on the target's disease marker: DSP148G casts DISEASE_SPL on the
    # user), then the target's ends; the handler's 1d6 Strength after it is a DS bug (yuan-ti
    # Fixes.NoStrengthFromAbsorbDisease): not ported
    148: ('Absorb Disease', INNATE, 1, -2, False,
          lambda L: [apply_if(SPLPROT_SPELLSTATE, DISEASE_STATE, 'DSP148G'), *cure_disease()]),
    # Adrenalin Control (66): Strength + 1d6 (opcode 44 is not diced: rolled)
    149: ('Adrenalin Control', INNATE, 1, -1, False, lambda L: rolled(6, lambda k: buff(44, HOUR, p1=k))),
    150: ('Biofeedback', INNATE, 1, -1, False, lambda L: [buff(0, HOUR, p1=1)]),            # AC -1
    151: ('Body Weaponry', INNATE, 1, -1, False, lambda L: [buff(282, HOUR, p1=2, p2=22)]),
    152: ('Cell Adjustment', INNATE, 1, -2, False,     # heal 2, ends Diseased
          lambda L: [hp(0, 0, 2), *cure_disease()]),
    153: ('Displacement', INNATE, 1, -1, False, lambda L: [buff(0, HOUR, p1=2)]),           # AC -2
    154: ('Enhanced Strength', INNATE, 1, -1, False, lambda L: [buff(44, HOUR, p1=24, p2=1)]),   # Str 24
    # Flesh Armor (59): AC at most 10 - the user's level (opcode 0 type 16, as Spirit Armor)
    155: ('Flesh Armor', INNATE, 1, -1, True, lambda L: [buff(0, HOUR, p1=10 - L, p2=16)]),
    156: ('Graft Weapon', INNATE, 1, -1, False, lambda L: [buff(54, HOUR, p1=1)]),          # +1 to hit
    # Lend Health: min(target's missing HP, user's HP - 5) moves from the user to the target. GemRB's TransferHP
    # (PST opcode, TRANSFER_HP_OP) moves min(target's missing HP, param1) from the user: exact while the user
    # has HP - 5 to spare. The floor: the user's minimum HP is 5 for the cast's second (opcode 208, applied
    # first), so the user stops at 5; the target still gains its whole missing HP then, and a user below 5 HP
    # is raised to 5 (no effect can read the user's HP on the target's side)
    157: ('Lend Health', INNATE, 1, -2, False,
          lambda L: [on_caster(buff(208, 1, p1=5, p2=1)), dict(op=TRANSFER_HP_OP, p1=999, p2=0, timing=1, dur=0, save=None)]),
    # Share Strength: a = min(24 - target Str, (user Str - 3) / 2): Borrowed (64) +a, the user Lent (65) -2a.
    # A fixed a = 3: opcode 326 tests only the actor it lands on, and no effect carries a value from the user
    # to the target, so neither side can see both Strengths
    158: ('Share Strength', INNATE, 1, -2, False,
          lambda L: [apply_if(SPLPROT_ANY, 0, 'DSPS158B'), on_caster(buff(44, HOUR, p1=-6))]),
})


# Telepathy (159-172), yuan-ti SpellRules.Default.cs / Battle.Effects.cs. A psionic-element attack (PSI_ATTACK)
# meets the psionic defence before its save (psi_defence_fx). The defence modes and Synaptic Static act only
# through the psionic defence and the power check: each sets a marker, GemRB scripting state
# SCRIPTINGSTATE<n+1> = 1 (opcode 282, p2 = n), which DSPsionics.py reads.
PSI_MARK = {163: 0, 166: 1, 167: 2, 169: 3, 171: 4, 172: 5}
MIND_OPCODES = (5, 24, 76, 128, 175)   # the port's charm, panic, feeblemind, confusion, hold (DS flags 0x26)
PSIONICS.update({
    # Charmed (10) 5 / 10 rounds, save vs spells; Mass Domination's record has area 1 (one target) too
    159: ('Domination', INNATE, 1, 90, False, lambda L: [cond(5, 5 * ROUND)]),
    160: ('Mass Domination', INNATE, 1, 120, False, lambda L: [cond(5, 10 * ROUND)]),
    # 1d8, save vs poison for half (flags 0x4010; GemRB save vs death = DS vs poison)
    161: ('Psychic Crush', INNATE, 1, 150, False, lambda L: [dmg(1, 8, kind='magic', save='poison')]),
    # Invisible (23), as the Invisibility spell: attacking ends it (opcode 20 type 0)
    162: ('Superior Invisibility', INNATE, 1, -1, False, lambda L: [buff(20, HOUR)]),
    # Can't Attack (33) 1d4 rounds, no save: opcode 39 sleep that damage does not wake (as Stinking Cloud)
    164: ('Ego Whip', INNATE, 1, 120, False, lambda L: rolled(4, lambda k: buff(39, k * ROUND, p2=1))),
    # Paralyzed (34) 1d4 rounds, no save (opcode 109, as Blood Flow)
    165: ('Id Insinuation', INNATE, 1, 180, False, lambda L: rolled(4, lambda k: buff(109, k * ROUND))),
    # Mind Bar (32): +75 magic resistance against mind spells (flags 0x26). GemRB has no resistance by kind: a
    # 75% roll at the cast makes the user immune to the port's mind opcodes for the hour (Domination's charm too)
    168: ('Mind Bar', INNATE, 1, -1, False,
          lambda L: [dict(buff(101, HOUR, p2=op), prob=(74, 0)) for op in MIND_OPCODES]),
    # Psionic Blast (170): unless saved (vs poison), hit points down to a fifth of the maximum (opcode 17 mode 2
    # sets them to 20% of the maximum; a target already below is raised to it, DS's negative Hurt is untraced)
    170: ('Psionic Blast', INNATE, 1, 60, False,
          lambda L: [dict(op=17, p1=20, p2=2, save='poison', timing=1, dur=0)]),
})
PSIONICS.update({sid: (name, INNATE, 1, -1, False, (lambda n: lambda L: [buff(282, HOUR, p1=1, p2=n)])(PSI_MARK[sid]))
                 for sid, name in ((163, 'Tower of Iron Will'), (166, 'Intellect Fortress'), (167, 'Mental Barrier'),
                                   (169, 'Mind Blank'), (171, 'Synaptic Static'), (172, 'Thought Shield'))})

# The psionic defence (task psionics-psionic-defence; psionics.md "Psionic defence and saves", 6698:0E68): an
# effect whose element is psionic alone meets the target's defence D before its save; two rolls of 1..D both over
# the attacker's kept check roll R resist it, so it lands with chance 1 - ((D - R) / D)^2 when D > R, else always.
# D = Wis - 7, a party member's best kept-up defence mode's rank + cost / 2 if better and payable (it pays), a
# monster's level if better, at least 1. An effect can test only the actor it lands on (opcode 326 + splprot), so
# the two sides meet in stats, all scripting states (opcode 282 p2 = stat - 156; free in the port):
#   PSI_DEF  (SCRIPTINGSTATE7) on the target: D. DSPsionics.py sets a party member's base value each pass; anyone
#            else has 0, and the hub DSPDEF sets it for the cast from Wis and level (max by later effects winning).
#   PSI_ROLL (SCRIPTINGSTATE8) on the caster: R. DSPsionics.py sets a PC's to its attack powers' pre-rolled d20,
#            DS1 monsters copy LOCALS DSPSR before casting (dscombat.psi_blocks). An unset roll (0) counts as 19.
#   PSI_LAND (SCRIPTINGSTATE21) on the caster: the land chance - 1, written by the bridge: the target's branch on
#            D casts DSPDB<D>, whose original-caster (target 9) 326s branch on R and cast DSPDL<chance - 1> there.
#   PSI_HIT  (SCRIPTINGSTATE22) on the target: +1 per attack until DSPsionics consumes it or a round passes.
# Last, GemRB's stat-based chance (probability low byte 100: 0..the caster's stat, EffectQueue first apply) casts
# the power's effects DSPS<id>H on the target with that chance; those keep DS's save. One 0-99 roll per queue
# (AddAllEffects), applied in order, so each step sees the stats the one before set. The chance is in whole
# percents. splprot rows 177-179 are the port's (gemrb/override/splprot.2da: GemRB's shared table plus these).
PSI_ATTACK = (159, 160, 161, 164, 165, 170)
PSI_DEF, PSI_ROLL, PSI_LAND, PSI_HIT = 162, 163, 176, 177
SCRIPTING_STATE1 = 156
SPLPROT_DEF_EQ, SPLPROT_ROLL_EQ, SPLPROT_LEVEL_GE, SPLPROT_WIS_GE = 177, 178, 179, 161
PSI_DMAX, PSI_RMAX, PSI_R_UNKNOWN = 40, 19, 19
TARGET_ORIGINAL = 9


def psi_land(d, r):
    """the attack's chance (whole percent) against defence d with the attacker's kept roll r."""
    r = r if 1 <= r <= PSI_RMAX else PSI_R_UNKNOWN
    return 100 if d <= r else round(100 * (1 - ((d - r) / d) ** 2))


def _state(stat, value, secs=ROUND):
    return dict(op=282, p1=value, p2=stat - SCRIPTING_STATE1, timing=0, dur=secs, save=None)


def _psi_attack_mark():
    return buff(318, ROUND, 1, PSI_HIT)


def psi_defence_fx(sid, hit=None):
    """the outer SPL's effects of psionic attack sid: mark, D for a non-party target, the bridge, the hit (the SPL
    `hit` holding the attack's own effects; DSPS<sid>H for a psionic power)."""
    return ([_psi_attack_mark(), apply_if(SPLPROT_DEF_EQ, 0, 'DSPDEF')]
            + [apply_if(SPLPROT_DEF_EQ, d, f'DSPDB{d:02d}') for d in range(1, PSI_DMAX + 1)]
            + [dict(apply_if(SPLPROT_ANY, 0, hit or f'DSPS{sid}H'), prob=(PSI_LAND, 100))])


def psi_defence_subs():
    """{resref: [effect]}: the hub, D values, bridges, land chances and each attack's hit SPL."""
    out = {'DSPDEF': [apply_if(SPLPROT_ANY, 0, 'DSPDV01')]
           + [e for d in range(2, PSI_DMAX + 1)
              for e in (apply_if(SPLPROT_WIS_GE, d + 7, f'DSPDV{d:02d}'), apply_if(SPLPROT_LEVEL_GE, d, f'DSPDV{d:02d}'))]}
    for d in range(1, PSI_DMAX + 1):
        out[f'DSPDV{d:02d}'] = [_state(PSI_DEF, d)]
        out[f'DSPDB{d:02d}'] = [dict(apply_if(SPLPROT_ROLL_EQ, r, f'DSPDL{psi_land(d, r) - 1:02d}'), tgt=TARGET_ORIGINAL)
                                for r in range(0, PSI_RMAX + 2)]
    for x in sorted({psi_land(d, r) - 1 for d in range(1, PSI_DMAX + 1) for r in range(0, PSI_RMAX + 2)}):
        out[f'DSPDL{x:02d}'] = [_state(PSI_LAND, x)]
    for sid in PSI_ATTACK:
        out[f'DSPS{sid}H'] = PSIONICS[sid][5](1)
    return out
PSI_AREA = {139: ('B', 40)}
PSI_SELF = {144, 145, 146, 149, 150, 151, 153, 154, 155, 156, 162, 163, 166, 167, 168, 169, 171, 172}
HIT_FX.update({139: (8205, 95), 140: (8305, 96), 141: (8215, 95), 142: (8202, 97), 143: (8300, 96),
               144: (None, 94), 145: (None, 96), 146: (None, 96), 147: (8221, 97), 148: (8307, 98),
               149: (None, 98), 150: (None, 96), 151: (None, 95), 152: (None, 97), 153: (None, 96),
               154: (None, 98), 155: (None, 95), 156: (None, 96), 157: (8309, 98), 158: (8309, 98),
               159: (8302, 98), 160: (8302, 97), 161: (8217, 97), 162: (None, 98), 163: (None, 94),
               164: (8206, 94), 165: (8217, 95), 166: (None, 97), 167: (None, 97), 168: (None, 96),
               169: (None, 94), 170: (8216, 97), 171: (None, 96), 172: (None, 97)})
# DS2 monster powers (task ds2-monster-attack-powers): the catalogue's innate MONS<id> rows that DS2.EXE's
# ovr29+0x149 gives a special-attack code (combat +0xE; .okf/reference/2e-dark-sun/monster-defenses.md "DS2 codes
# in DS2.EXE"), keyed by power id, written as DSMN<id>.SPL innate spells (game 'mons', built into DS2's
# projectl.ids). Range, area, dice, save, element and condition (eff) from spell-catalogue-ds2.md; durations are
# the dice averaged. Mode-0 powers (MONS_OWN) are memorised and cast by DSCOMBAT; on-hit powers (MONS_ON_HIT) ride
# the natural weapon (actors.on_hit_effects). 27 is DS2's wizard Dispel Magic (SPIN 27, the giant skeleton's).
MONS = {
    27: ('Dispel Magic', INNATE, 3, 200, False, lambda L: [buff(58, 0, timing=1)]),            # as DS2 151
    270: ('Paralyzing Touch', INNATE, 1, -2, False, lambda L: [cond(175, 7 * ROUND, 'poison')]),  # 2d6 rounds
    286: ('Buffet', INNATE, 1, 40, False, lambda L: no_attacks(4 * ROUND, 'petr')),       # No Attacks 1d6 rounds
    287: ('Pin', INNATE, 1, 1, False, lambda L: stuck(3 * ROUND, None)),                  # Cannot Move 1d4 rounds
    # Engulfed (condition 30, "indefinite", no save): held for the fight, as the port's other indefinite
    # conditions (FIGHT). No source-linked release or turn escape roll here (monster-defenses.md).
    288: ('Engulf', INNATE, 1, -2, False, lambda L: [cond(175, FIGHT, None)]),      # range 1: touch
    289: ('Wind Breath', INNATE, 1, 600, False, lambda L: [dmg(2, 6, kind='crushing', save='breath')]),
    # Suffocating: keep the initial damage only. A permanent CON drain would miss DS2's escape check.
    290: ('Suffocating Breath', INNATE, 1, 200, False,
          lambda L: [dmg(1, 2, kind='crushing', save='petr', half=False)]),
    291: ('Fire Breath', INNATE, 1, 200, False, lambda L: [dmg(4, 10, kind='fire', save='breath')]),
    293: ('Earth Tremor', INNATE, 1, 0, False, lambda L: [dmg(4, 6, kind='crushing', save='petr')]),
    294: ('Terror', INNATE, 1, -2, False, lambda L: [cond(24, 7 * ROUND, sb=2)]),          # Afraid 2d6 rounds
    295: ('Shard Burst', INNATE, 1, -2, False,                                           # Blind 0d1 rounds
          lambda L: [dmg(2, 6, kind='crushing', save='poison'), cond(74, MIN_ROUND, 'poison')]),
    # Keep the burn on a separate source so cures work even for a natural weapon hit.
    297: ('Burning Touch', INNATE, 1, -2, False,
          lambda L: [dmg(1, 10, kind='fire', save='poison', half=False),
                     dict(cond(REMOVE_BY_RES, 0, 'poison', timing=1), res='DSMN297B'),
                     dict(apply_if(SPLPROT_ANY, 0, 'DSMN297B'), save='poison')]),
    298: ('Magma Blast', INNATE, 1, 90, False, lambda L: [dmg(10, 6, kind='fire', save='poison')]),
    300: ('Psionic Blast', INNATE, 1, 240, False, lambda L: [cond(175, 8 * ROUND)]),       # Paralyzed 3d4 rounds
    304: ('Paralyzing Poison', INNATE, 1, 120, False, lambda L: [cond(175, 5 * ROUND, 'poison')]),  # 2d4 rounds
    319: ('Confusing Gaze', INNATE, 1, -2, True, lambda L: [cond(128, (2 + L) * ROUND)]),  # 2d1+1/lvl rounds
}
MONS_AREA = {27: ('B', 120), 289: ('B', 600), 290: ('B', 200), 291: ('B', 200), 293: ('B', 720),
             295: ('B', 160), 300: ('C', (280, 1))}
MONS_SELF = {293}    # range 0, area 720: centred on the caster (PSF_IGNORE_CENTER spares it)
MONS_PSI = {300}     # the psionic element: psionic-immune creatures block it (PSI_SECTYPE)
# DS2.EXE runs the psionic defence for these too (task ds2-monster-psionic-defence, .okf/gameplay/psionics.md "DS2
# monster powers and the psionic defence"): the resistances routine (ovr28, file 0x851A5) calls the defence
# (ovr7, file 0x61E94) for an effect whose element is exactly 0x400, and the apply (ovr10+0xEC0) then skips the
# effect. So DSMN300's SPL is psi_defence_fx's chain and its effects sit in DSMN300H (write_mons).
# DS2.EXE ovr29+0x149 by code. Mode 0 (the creature's own power); code 4's 292 (no creature has 4) has no damage
# or condition, so it is left out.
MONS_OWN = {1: 289, 2: 290, 3: 291, 6: 293, 7: 288, 9: 295, 10: 298, 12: 300, 15: 304, 17: 27, 19: 319,
            20: 288}
# Modes 1-3 by code: (mode 1 = the first attack, mode 2 = the last, mode 3 = the others). Kept: mode 2 for codes
# 1-4 and 18 is 287 except on a natural 20, and 13's 288 needs a natural 18+ (ovr4+0x2753). Weapon effects
# lack the attack roll, so omit these Engulfs. Code 12's 301 has no damage or condition: dropped. Code 14's
# 303 is mode 2 only, which its one-attack creatures never reach (index 0 is mode 1); code 16 (318) has no
# creature with it.
MONS_ON_HIT = {c: {1: 286, 2: 287} for c in (1, 2, 3, 4, 18)}
MONS_ON_HIT.update({8: {1: 294}, 10: {1: 297, 2: 297, 3: 297},
                    20: {1: 297, 2: 297, 3: 297}, 11: {1: 270, 2: 270, 3: 270}})
GAMES = {'ds1': (SPELLS, AREA, RANGE_PER_LEVEL), 'ds2': (DS2_SPELLS, DS2_AREA, DS2_RANGE_PER_LEVEL),
         'psi': (PSIONICS, PSI_AREA, {}), 'mons': (MONS, MONS_AREA, {})}

# Fruit and potions (task fruit-potion-other-spells). USE on a fruit or potion casts its spell on the user alone, caster
# level 6, whatever the spell's own target is, and takes it: DS1 91F7:03D0 (file 0x8B8D9, RDFF 31017-31040), DS2 file
# 0x99C39 (RDFF 31900-31999), both through the one-target router (0x598:0x89 / 0x608:0x89), which places no ground field.
# From id 249 (DS1) / 326 (DS2) the user's hit points become the maximum instead. ITEM_SPELLS use fixed-level
# DSIT<id> files even when an imported book also needs a levelled DSSP file for the same id.
ITEM_LEVEL = 6
ITEM_SPELLS = {
    'ds1': {
        24: ('Strength', lambda L: rolled(6, lambda k: buff(44, 6 * L * TURN, p1=k))),   # +1d6, L hours of 60 rounds
        # Blessed (7) for 1 + L rounds and Extra Hit Points (69) 1d8 for 600 = 10 rounds (80F5:3142)
        81: ('Aid', lambda L: [dict(e, dur=(1 + L) * ROUND) for e in bless(L)] + rolled(8, lambda k: buff(18, TURN, p1=k))),
        82: ('Barkskin', ds2_barkskin),                                  # AC 6 - L / 4 (80F5:39B7), saves +1 (text)
        99: ('Dispel Magic', SPELLS[27][5]),
        102: ('Prayer', lambda L: ds2_subs()[ds2_prayer_sub(True, L)]),  # the user is on the caster's side
        134: ('Ironskin', lambda L: rolled(6, lambda k: buff(218, HOUR, p1=k))),   # 1d6 charges, one a blow
        249: ('Restore hit points', lambda L: [hp(0, 0, 999)]),
    },
    'ds2': {
        168: ('Cloak of Bravery', lambda L: DS2_SCRIPT_COND[18][0]),     # condition 18 Brave
        # ends what Remove Paralysis does (the same handler, ovr10+0x1EC0), then keeps it off (condition 41): slow,
        # hold (three opcodes), cannot move
        176: ('Free Action', lambda L: ds2_remove_paralysis(L)
              + [buff(101, L * TURN, p2=op) for op in (40, 109, 175, HOLD_UNDEAD_OP, 176)]),
        179: ('Neutralize Poison', lambda L: [buff(11, 0, timing=1), dict(buff(321, 0, timing=1), res=cond_res(71, True))]),
        184: ('Protection from Lightning', lambda L: [buff(29, L * TURN, p1=50)]),   # as Protection from Fire
        201: ('Iron Skin', lambda L: [buff(218, HOUR, p1=21)]),          # 6d6 charges (dice averaged)
        326: ('Restore hit points', lambda L: [hp(0, 0, 999)]),
    }}
# no effect on the user: Creeping Doom (DS2 potion 31935) only fills the pool of 1000 points (DS:627E, ovr10+0x153D) that
# its ground field's tick (ovr24+0x1249, field 0xDD) deals out, and a potion places no field
ITEM_NO_EFFECT = {'ds1': (), 'ds2': (222,)}
# DS1's hit visual and sound of the ITEM_SPELLS, as HIT_FX (249 has no power record)
ITEM_HIT_FX = {24: (8309, 94), 81: (8301, 96), 82: (8301, 94), 99: (8211, 97), 102: (8308, 96), 134: (8301, 94)}


# DS1 party import: the rest of ds1import.SPELLS, under DS2 SPIN ids. Keep these after the DS1
# scroll spells and ITEM_SPELLS so shared effects need no forward references. Level, range,
# targets and conditions are DS2's even when the effect is shared. NONE keeps a spell in the
# book when its special handler has no IE implementation yet.
DS2_IMPORT = {
    2: ('Burning Hands', WIZARD, 1, 40, True, lambda L: [dmg(1, 3, 2 * L, 'fire', 'spells')]),
    5: ('Color Spray', WIZARD, 1, 80, False, same(5)),
    6: ('Enlarge', WIZARD, 1, -2, True, NONE),
    7: ('Gaze Reflection', WIZARD, 1, -2, True,
        lambda L: [dict(buff(207, (2 + L) * ROUND), res=mons_resref(319))]),
    10: ('Shield', WIZARD, 1, -1, True, same(10)),
    11: ('Shocking Grasp', WIZARD, 1, -2, True, lambda L: [dmg(1, 8, L, 'electricity')]),
    15: ('Flaming Sphere', WIZARD, 2, 120, False, lambda L: [dmg(2, 4, kind='fire', save='spells')]),
    16: ('Fog Cloud', WIZARD, 2, 30, False, NONE),
    19: ('Acid Arrow', WIZARD, 2, 800, True,   # Acid lasts 1 + 20L ticks, 60 ticks per round
         lambda L: same(19)(L) + [dmg(2, 4, kind='acid', timing=4, delay=i * ROUND)
                                  for i in range(1, 1 + L // 3)]),
    20: ('Mirror Image', WIZARD, 2, -1, True, same(20)),
    21: ('Protection from Paralysis', WIZARD, 2, -2, True,
         lambda L: [buff(101, L * TURN, p2=op) for op in (109, 175, HOLD_UNDEAD_OP)]),
    22: ('Scare', WIZARD, 2, 90, True, lambda L: [buff(24, (2 + L) * ROUND)]),
    24: ('Strength', WIZARD, 2, -2, True, ITEM_SPELLS['ds1'][24][1]),
    26: ('Blink', WIZARD, 3, -1, True, lambda L: [buff(BLINK_OP, L * ROUND, p2=1)]),
    27: ('Dispel Magic', WIZARD, 3, 200, False, same(27)),
    31: ('Hold Person', WIZARD, 3, 200, True, same(87)),
    32: ('Hold Undead', WIZARD, 3, 60, True, same(32)),
    35: ('Minor Malison', WIZARD, 3, 60, True, lambda L: [buff(op, 2 * L * ROUND, -1) for op in range(33, 38)]),
    36: ('Protection from Missiles', WIZARD, 3, -2, True, lambda L: [buff(83, L * TURN, p2=WEAPON_PRO[1])]),
    38: ('Spirit Armor', WIZARD, 3, -1, True, same(39)),
    39: ('Vampiric Touch', WIZARD, 3, -2, True, vampiric_touch),
    41: ('Confusion', WIZARD, 4, 200, True, lambda L: [cond(128, (2 + L) * ROUND, sb=-2)]),
    42: ('Fear', WIZARD, 4, 240, True, lambda L: [cond(24, (1 + L) * ROUND)]),
    45: ('Improved Invisibility', WIZARD, 4, -2, True, lambda L: [buff(20, (4 + L) * ROUND, p2=1)]),
    46: ('Minor Globe of Invulnerability', WIZARD, 4, -1, True, same(48)),
    47: ('Minor Spell Turning', WIZARD, 4, -1, False,
         lambda L: [buff(228, FIGHT, 1, TURNABLE_SECTYPE)]),
    50: ('Rainbow Pattern', WIZARD, 4, 40, False, same(51)),
    51: ('Solid Fog', WIZARD, 4, 90, True, lambda L: stuck(ROUND, None)),
    53: ('Stoneskin', WIZARD, 4, -2, True, lambda L: rolled(4, lambda k: buff(218, HOUR, p1=k + L // 2))),
    55: ('Wall of Fire', WIZARD, 4, 180, True, lambda L: [dmg(2, 6, L, 'fire')]),
    56: ('Wall of Ice', WIZARD, 4, 0, True, NONE),
    57: ('Chaos', WIZARD, 5, 0, True, lambda L: [cond(128, L * ROUND)]),
    58: ('Cloud Kill', WIZARD, 5, 30, True, lambda L: [dmg(1, 10, kind='poison')]),
    60: ('Conjure Elemental', WIZARD, 5, 180, True, ds2_conjure),
    61: ('Dismissal', WIZARD, 5, 30, False, NONE),
    62: ('Dominate', WIZARD, 5, 0, True, lambda L: [cond(5, FIGHT, sb=-2)]),
    65: ('Lower Resistance to Magic', WIZARD, 5, 180, True,
         lambda L: [dict(buff(166, (1 + L) * ROUND, 50, 2), resist=0)]),
    66: ('Summon Shadow', WIZARD, 5, 30, True, lambda L: [summon_fx(DS2_SUMMONS[66], (1 + L) * ROUND)]),
    67: ('Wall of Force', WIZARD, 5, 90, True, NONE),
    68: ('Wall of Stone', WIZARD, 5, 0, True, NONE),
    166: ('Abjure', PRIEST, 4, 30, False,
          lambda L: [apply_if(68, 0, 'D2ABJURE')]),
    167: ('Blood Flow', PRIEST, 4, -2, False,
          lambda L: [apply_if(SPLPROT_ALLY, 0, 'D2BLOOD'),
                     dict(apply_if(SPLPROT_ENEMY, 0, 'D2PARAL'), save='spells')]),
    168: ('Cloak of Bravery', PRIEST, 4, -2, False, ITEM_SPELLS['ds2'][168][1]),
    169: ('Cloak of Fear', PRIEST, 4, -2, False,
          lambda L: [dict(buff(232, FIGHT, p1=1), res='D2FRIGHT')]),
    175: ('Focus Heat', PRIEST, 4, 180, True, lambda L: [dmg(2, 6, L, 'fire', 'spells')]),
    176: ('Free Action', PRIEST, 4, -2, True, ITEM_SPELLS['ds2'][176][1]),
    179: ('Neutralize Poison', PRIEST, 4, -2, False, ITEM_SPELLS['ds2'][179][1]),
    180: ('Poison', PRIEST, 4, -2, False, lambda L: [dict(e, save='poison') for e in DS2_SCRIPT_COND[71][0]]),
    183: ('Protection from Evil 10', PRIEST, 4, -2, True,
          # DS2 0x82008: condition 76 renews 75 around its bearer. First burst now,
          # then CastSpellOnCondition(Myself, EveryRound) fires the same ally PRO.
          lambda L: [on_caster(dict(buff(232, L * TURN, p2=10), res='D2PULSE')),
                     apply_if(SPLPROT_ANY, 0, 'D2WARD')]),
    184: ('Protection from Lightning', PRIEST, 4, -2, True, ITEM_SPELLS['ds2'][184][1]),
    190: ('Conjure Air Elemental', PRIEST, 5, 90, True, lambda L: [summon_fx(DS2_SUMMONS[190], (10 + L) * ROUND)]),
    191: ('Conjure Fire Elemental', PRIEST, 5, 90, True, lambda L: [summon_fx(DS2_SUMMONS[191], (10 + L) * ROUND)]),
    192: ('Conjure Earth Elemental', PRIEST, 5, 960, True, lambda L: [summon_fx(DS2_SUMMONS[192], (10 + L) * ROUND)]),
    193: ('Conjure Water Elemental', PRIEST, 5, 240, True, lambda L: [summon_fx(DS2_SUMMONS[193], L * TURN)]),
    196: ('Cause Critical Wounds', PRIEST, 5, -2, False, lambda L: [dmg(3, 9)]),
    197: ('Deflection', PRIEST, 5, -1, True,
          lambda L: [buff(83, (10 + L) * ROUND, p2=WEAPON_PRO[1])]),
    198: ('Dispel Evil', PRIEST, 5, -2, True,
          lambda L: [dict(buff(177, L * ROUND), res='D2AC198', special=1),
                     *(dict(buff(op, L * ROUND), res='D2HIT198') for op in (248, 249))]),
    200: ('Insect Plague', PRIEST, 5, 1440, True, lambda L: [buff(24, ROUND)]),
    201: ('Iron Skin', PRIEST, 5, -2, False, ITEM_SPELLS['ds2'][201][1]),
    203: ('Quicksand', PRIEST, 5, 180, True, lambda L: stuck(ROUND)),
    204: ('Raise Dead', PRIEST, 5, 90, False, same(136)),
    205: ('Slay Living', PRIEST, 5, 90, False, same(137)),
    208: ('Wall of Fire', PRIEST, 5, 960, True, lambda L: [dmg(4, 4, 1, 'fire')]),
}
DS2_SPELLS.update(DS2_IMPORT)
DS2_EFF.update({5: 69, 6: 32, 7: 84, 10: 89, 19: 1, 20: 46, 21: 48, 22: 35, 26: 11, 27: 68, 31: 69,
                32: 69, 35: 88, 36: 47, 38: 94, 41: 21, 42: 35, 45: 53, 46: 55, 47: 85, 50: 69, 51: 66,
                53: 96, 57: 21, 62: 20, 65: 61, 168: 18, 169: 36, 176: 41, 179: -71, 180: 71, 183: 76,
                184: 78, 197: 47, 198: 28, 200: 35, 201: 57, 203: 66})
DS2_SELF.update({10, 20, 26, 38, 46, 47, 60, 82, 97, 107, 197, *DS2_SUMMONS})
DS2_RANGE_PER_LEVEL.update({6: 15, 22: 10, 56: 20, 57: 15, 62: 20, 68: 15})
DS2_AREA.update({2: ('C', 40), 5: ('C', 160), 15: ('B', 20), 16: ('B', 120), 22: ('B', 60),
                 27: ('B', 120), 35: ('E', 80), 41: ('B', 240), 42: ('C', 480), 50: ('B', 120),
                 51: ('W', 40), 55: ('W', (0, 80)), 56: ('W', 120), 57: ('B', 160), 58: ('B', 80),
                 67: ('W', (0, 40)), 68: ('W', (0, 80)), 183: ('A', 40), 200: ('B', 720),
                 203: ('B', 120), 208: ('W', (0, 80))})
# DS2.EXE area templates (208 uses 55's template). Repeat the field effect while it lasts.
DS2_WALL_THICKNESS.update({51: 80, 55: 60, 56: 12, 67: 8, 68: 8, 208: 60})
DS2_LASTING.update({50: lambda L: 4, 51: lambda L: 5 + L, 55: lambda L: L, 58: lambda L: L,
                    200: lambda L: 2 * L, 203: lambda L: 10 + L, 208: lambda L: L})


def item_spl(sid, game):
    """the SPL a fruit or potion with spell id `sid` applies to its user, or None (no effect, or not ported)."""
    if sid in ITEM_NO_EFFECT[game]:  # Creeping Doom has a book entry but no potion effect
        return None
    if sid in ITEM_SPELLS[game]:
        return f'DSIT{sid:03d}'
    return resref(sid) if sid in GAMES[game][0] else None


def _castable_table(sid, game):
    """the GAMES table that holds castable `sid` of `game` with an effect in the port, or None: the spells, DS1's
    psionic powers, DS2's monster powers (27 Dispel Magic among them)."""
    for t in (game, 'psi' if game == 'ds1' else 'mons'):
        if sid in GAMES[t][0]:
            return t if GAMES[t][0][sid][5] is not NONE else None
    return None


def castable_name(sid, game):
    """the name of castable `sid`, or None (see _castable_table)."""
    t = _castable_table(sid, game)
    return GAMES[t][0][sid][0] if t else None


def castable(sid, game):
    """(SPL resref, IE target type, IE range) of castable `sid` at ITEM_LEVEL, for an item that casts it, or None (the
    port has no such spell, or it does nothing). The target type is the SPL's own: 1 a creature, 3 a dead one, 4 a
    point, 5 the caster."""
    t = _castable_table(sid, game)
    if t is None:
        return None
    res = {'psi': f'DSPS{sid}', 'mons': mons_resref(sid)}.get(t, resref(sid))
    return res, spl(sid, -1, -1, t, game)[0x72 + 0x0C], ie_range(sid, ITEM_LEVEL, t)


def item_subs(game):
    """{resref: [effect]} of the ITEM_SPELLS."""
    return {f'DSIT{sid:03d}': hit_effects(sid, game) + fx(ITEM_LEVEL) for sid, (_, fx) in ITEM_SPELLS[game].items()}


def mons_resref(pid):
    return f'DSMN{pid:03d}'


def area_size(sid, level, game='ds1'):
    shape, size = GAMES[game][1][sid]
    if isinstance(size, tuple):                    # (base, per level)
        return size[0] + size[1] * level
    return size * level if shape == 'C' and (game, sid) not in FIXED_CONES else size


def lasting_rounds(sid, level, game='ds1'):
    """rounds a lasting area stays (0: one explosion or one pass)."""
    if sid == 12 and game in ('ds1', 'ds2'):
        return 5 + level  # DS2 template 2: 2d4 + level, despite the instant cast
    return DS2_LASTING[sid](level) if game == 'ds2' and sid in DS2_LASTING else 0


def explosion_radius(shape, size):
    """port px: a circle's radius, a line's full width and a wall's full length are its DS area, a cone's reach
    half of it."""
    return size * PX_PER_SIXTEENTH // (2 if shape == 'C' else 1)


def pro_name(shape, size, sid=None, level=1):
    """DSP<shape><size:03>, or DSP<shape><SPIN id:03><level> for a wall or a lasting area (one spell's own)."""
    return f'DSP{shape}{sid:03d}{level:X}' if sid is not None else f'DSP{shape}{size:03d}'


def pro_key(sid, level, game='ds1'):
    """(name, shape, DS area, rounds, thickness, cone degrees) of the projectile spell `sid` casts at caster level
    `level`; thickness (sixteenths along the caster's facing) is a wall's, else 0."""
    shape = GAMES[game][1][sid][0]
    size, rounds = area_size(sid, level, game), lasting_rounds(sid, level, game)
    thick = DS2_WALL_THICKNESS[sid] if shape == 'W' else 0
    if game == 'ds2':
        if sid in DS2_SQUARES:
            thick = size
            # Share one PRO across levels for a fixed square (projectl.ids 200 is reserved for weapons).
            if not rounds and isinstance(DS2_AREA[sid][1], int):
                level = 1
        elif sid == 25:                         # Web: quarter turn, twice as wide as deep
            size, thick = 2 * size, size
        elif sid == 15:                         # Flaming Sphere: unturned 1:6 line
            thick = 6 * size
        if thick and shape == 'B':
            shape = 'W'
    angle = CONE_ANGLES.get((game, sid), CONE_WIDTH) if shape == 'C' else 0
    own = thick or rounds or (game, sid) in CONE_ANGLES
    return pro_name(shape, size, sid if own else None, level if own else 1), shape, size, rounds, thick, angle


def projectiles(game='ds1'):
    """[(name, shape, DS area, rounds, thickness, cone degrees)] in projectl.ids order (pro_value), including DS2 monster
    powers' (MONS_AREA)."""
    out = []
    for g in [game] + (['mons'] if game == 'ds2' else []):
        table, area, _ = GAMES[g]
        for sid in area:
            last = DS2_MAX_LEVEL if g == 'ds2' else MAX_LEVEL
            for lv in (range(1, last + 1) if table[sid][4] else [1]):
                p = pro_key(sid, lv, g)
                if p not in out:
                    out.append(p)
    if game == 'ds2':
        import math
        for (_, a, b), name in DS2_FIRE_WALLS.items():
            # Project the endpoint vector onto the helper's facing before SetupWall compresses y.
            # Include half a cell at either end. Template 22 is 60 sixteenths across.
            x, y = divmod(b - a, 1000)
            c, s = (math.sqrt(.5),) * 2 if x and y else (1, 0) if x else (0, 1)
            along = (x * c + y * s / .75) * 16
            across = 60 / math.hypot(s, .75 * c)
            rounds = {'DSFW312': 19, 'DSFW317L': 12, 'DSFW317R': 12, 'DSFW164': 20}[name]
            out.append((name, 'W', round(across), rounds, round(along + 16), 0))
        # Template 46, coincident endpoints. One row across the south-facing helper.
        for k, name in FOG_FIELDS.items():
            out.append((name, 'W', 60, 20 + k, 16, 0))
    return out


def pro_value(i):
    """Assign area IDs from 1 up, skipping melee and ranged weapon projectiles."""
    value = i + 1 + (i + 1 >= MELEE_PRO)
    return value + (value >= WEAPON_PRO[1])


def weapon_pro():
    """PRO V1.0 single-target missile for WEAPON_PRO: type 2, speed 20, no BAM; 0x300 bytes like pro(), since
    GemRB's PROImporter seeks to 0x1AC (a 0x100 file logs "Invalid seek position 428")."""
    b = bytearray(0x300)
    b[0:8] = b'PRO V1.0'
    struct.pack_into('<HH', b, 0x08, 2, 20)
    return bytes(b)


def bolt_art():
    """DS1 SPIN 33, thrown index 5 -> OJFF 8108. Tile the horizontal arc across
    the wall, then apply SetupWall's facing and isometric projection."""
    import numpy as np
    from PIL import Image
    import dsimg
    import scmd
    from ie import formats
    from paths import DS1_DATA
    from region import Game

    ds = Game(DS1_DATA)
    bmp, sc = struct.unpack_from('<HH', ds.objex.get('OJFF', 8108), 12)
    chunk = ds.objex.get('BMP ', bmp)
    starts, records = scmd.parse(ds.objex.get('SCMD', sc))
    strips = []
    for fr, *_ in scmd.sequence(records, starts[4]):  # horizontal, west
        f = dsimg.decode_object(chunk, fr)
        arc = np.frombuffer(bytes(f.px), np.uint8).reshape(f.h, f.w)
        # Join identical ends so the flashes meet even as their heights change.
        strip = Image.fromarray(np.tile(np.hstack((arc, arc[:, ::-1])), (1, 2)))
        strips.append(strip.resize((480, f.h * 2), Image.Resampling.NEAREST))
    frames, cycles = [], []
    for face in range(16):  # S, SSW, ... E, ...
        cycles.append(list(range(len(frames), len(frames) + len(strips))))
        for strip in strips:
            img = strip.rotate((12 - face) * 22.5, expand=True)
            img = img.resize((img.width, round(img.height * .75)), Image.Resampling.NEAREST)
            frames.append((np.asarray(img), img.width // 2, img.height // 2))

    vvc = bytearray(0x1ec)
    struct.pack_into('<8s8s', vvc, 0, b'VVC V1.0', b'D1BOLT')
    struct.pack_into('<I', vvc, 0x20, 9)  # BAM | LOOP
    struct.pack_into('<IIII', vvc, 0x34, 15, 16, 0, 8)  # fps, orientations, initial, FACE_FIXED
    struct.pack_into('<I', vvc, 0x5c, 15)  # one second independent of the one-pass wall
    struct.pack_into('<I', vvc, 0x68, 1)   # first sequence
    return formats.write_bam(frames, cycles, ds.world_pal), vvc


def pro(shape, size, rounds=0, thick=0, angle=CONE_WIDTH, *, game='ds1'):
    """PRO V1.0 area projectile (0x300 bytes, GemRB PROImporter layout); `thick`: a wall's DS extent along the
    caster's facing."""
    b = bytearray(0x300)
    b[0:8] = b'PRO V1.0'
    ext = PEF_WALL if thick or shape in 'LW' else 0
    struct.pack_into('<HH', b, 0x08, 3, 20 if shape == 'C' else 0)  # type: area, speed (0: at the target)
    # DS1 circles and lines include the caster subject to allegiance (612E:2DCC, 2A99).
    # DS2 includes it only for allies' areas (Bless) and any-side buffs (Haste).
    ignore_caster = shape == 'C' if game == 'ds1' else shape not in 'AO'
    struct.pack_into('<I', b, 0x0c, PSF_IGNORE_CENTER if ignore_caster else 0)
    # 'E': enemies only (Curse)
    aflags = (PAF_CONE if shape == 'C' else PAF_ALLIES if shape == 'A' else PAF_ENEMIES if shape == 'E'
              else 0)                                       # else everyone, in sight
    if game == 'ds1' and (shape, size) == ('L', 40) and not thick:
        ext |= 16             # PEF_TRAIL passes wall orientation to the centre VVC
        aflags |= 0x400       # PAF_VVC
        struct.pack_into('<8s', b, 0x21c, b'D1BOLT')
    struct.pack_into('<I', b, 0x2c, ext)
    struct.pack_into('<I', b, 0x200, aflags)
    width = explosion_radius(shape, size)
    # a wall (Projectile::SetupWall): trigger radius = its extent along the caster's facing, explosion radius =
    # across it. A line is long along the facing, a DS2 wall long across it and its template's thickness along.
    trigger = width * LINE_LENGTH if shape == 'L' else thick * PX_PER_SIXTEENTH
    struct.pack_into('<HH', b, 0x204, trigger, width)
    # a wall lasts Delay * explosion count ticks and re-hits a target after Delay (HasBeenHitRecently): count 0
    # ends it after one pass, so each target is hit once; a burst explodes count times, Delay ticks apart.
    # A lasting area (DS2_LASTING) re-hits once a round. No hardcoded explosion type.
    if rounds:
        struct.pack_into('<H', b, 0x210, TICKS_PER_ROUND)
    elif ext & PEF_WALL:
        struct.pack_into('<H', b, 0x210, WALL_DELAY)
    b[0x216], b[0x217] = rounds if rounds else 0 if ext & PEF_WALL else 1, 0xff
    struct.pack_into('<H', b, 0x224, angle if shape == 'C' else 0)
    return bytes(b)


# DSUN.EXE 751E3 skips the sound too if the cast object is -1 (Fireball).
DS1_CAST = {
    1: (8301, 78), 8: (8304, 80), 9: (8007, 77), 12: (8304, 77), 19: (8000, 80),
    23: (8303, 77), 25: (8304, 77), 27: (8004, 79), 29: (8005, 81), 32: (8304, 80),
    33: (8006, 81), 34: (8008, 78), 39: (8301, 78), 42: (8306, 82), 45: (8209, 83),
    46: (8304, 77), 48: (8003, 81), 51: (8304, 77), 64: (8304, 83), 66: (8309, 82),
    67: (8309, 79), 70: (8304, 82), 71: (8304, 80), 74: (8309, 81), 78: (8304, 82),
    79: (8304, 77), 80: (8002, 79), 87: (8304, 82), 132: (8008, 82), 136: (8012, 82),
    137: (8012, 84), 139: (8003, 77), 140: (8003, 77), 141: (8009, 82), 142: (8001, 77),
    143: (8303, 83), 144: (8301, 79), 145: (8201, 82), 146: (8301, 83), 149: (8307, 83),
    150: (8301, 78), 151: (8002, 81), 152: (8307, 79), 153: (8301, 77), 154: (8307, 81),
    155: (8301, 83), 156: (8308, 82), 159: (8304, 82), 160: (8304, 84), 161: (8011, 83),
    162: (8301, 84), 163: (8418, 77), 164: (8004, 80), 165: (8010, 83), 166: (8305, 84),
    167: (8309, 80), 168: (8301, 82), 169: (8307, 79), 170: (8010, 77), 171: (8305, 81),
    172: (8300, 84),
}
# Private PRO rows after the weapon row. 7530C indexes the three-byte table before the powers.
DS1_FLIGHT = {
    9: ('D1FL009', 8109, 71), 28: ('D1FL028', 8105, 73), 8: ('D1FL008', 8102, 74),
    19: ('D1FL019', 8100, 73), 29: ('D1FL029', 8106, 73), 33: ('D1FL033', 8108, 73),
    34: ('D1FL034', 8110, 72), 54: ('D1FL054', 8111, 71), 76: ('D1FL076', 8103, 71),
    137: ('D1FL137', 8115, 71), 139: ('D1FL139', 8103, 72), 140: ('D1FL140', 8115, 72),
    141: ('D1FL141', 8112, 71), 142: ('D1FL142', 8102, 71), 161: ('D1FL161', 8114, 71),
    164: ('D1FL164', 8104, 71), 165: ('D1FL165', 8104, 74), 170: ('D1FL170', 8113, 73),
}


def flight_pro(sid):
    name, oid, sound = DS1_FLIGHT[sid]
    # Keep the area and target filters of the original burst, without changing other spells sharing it.
    b = bytearray(pro(*pro_key(sid, 1)[1:]) if sid in GAMES['ds1'][1] else weapon_pro())
    struct.pack_into('<H', b, 0x0a, 20)
    struct.pack_into('8s', b, 0x10, f'D1S{sound:03d}'.encode())
    struct.pack_into('8s', b, 0x104, name.encode())
    b[0x133] = 1 if oid == 8111 else 9   # growing boulder has no facing
    return bytes(b)


def projectile_value(sid, level, game='ds1', build=None):
    """the SPL extended header's projectile field: projectl.ids value + 1 (1 = none), in the projectl.ids of
    the game being built (`build`, by default `game`)."""
    if (game == 'ds1' or game == 'psi' and build != 'ds2') and sid in DS1_FLIGHT:
        return WEAPON_PRO[1] + 2 + list(DS1_FLIGHT).index(sid)
    if sid not in GAMES[game][1]:
        return 1
    names = [p[0] for p in projectiles(build or ('ds1' if game == 'psi' else game))]
    return pro_value(names.index(pro_key(sid, level, game)[0])) + 1


def resref(sid):
    return f'DSSP{sid:03d}'


def ds_range(sid, level, game='ds1'):
    """the DS range in sixteenths of a cell at caster level `level` (8BEB:07F3)."""
    table, area, per_level = GAMES[game]
    rng = table[sid][3]
    if sid in area and area[sid][0] == 'C':   # DS aims a cone as far as its size, but it reaches only half:
        return area_size(sid, level, game) // 2   # GemRB casts once in range, so a farther aim hits no one
    if rng < 0:
        return {-1: 8, -2: 28}[rng]
    return (rng + per_level.get(sid, 0) * level) * 4


def ie_range(sid, level, game='ds1'):
    return max(1, round(ds_range(sid, level, game) * PX_PER_SIXTEENTH / 16))


def feature(e, level):
    # word 1: IsVariable (`special`, e.g. State:Set's spell-state mode); word 2: IsSaveForHalfDamage
    special = (0x10000 if e.get('half') else 0) | e.get('special', 0)
    save = SAVE[e['save']] if e.get('save') else 0
    # target: 2 preset (the spell's target), 1 the caster (on_caster)
    return struct.pack('<HBBiiBBIBB8siiiiI', e['op'], e.get('tgt', 2), level, e['p1'], e['p2'], e['timing'], e.get('resist', 1), e['dur'],
                       *e.get('prob', (100, 0)), e.get('res', '').encode(), e.get('n', 0), e.get('sides', 0), save, e.get('sb', 0),
                       special)


# DS2 DSUN.EXE 0x8369C compares zero-based DATA ids before testing 80/107.
# Use the primary type so spell turning and missiles keep the secondary type.
WEATHER_SCHOOL = 10
DS2_WEATHER = {33, 70, 59, 94}  # Lightning Bolt, Chain Lightning, Cone of Cold, Incendiary Cloud


def spl(sid, name_ref, desc_ref, game='ds1', build=None, at=None, *, shrapnel=False, resisted=False):
    """SPL V1 of `sid` from GAMES[game]; `build` is the game being built (its projectl.ids and hit effects),
    by default `game` (game 'psi', the psionic powers, is built into either; by default DS1). `at`: one header, which
    any caster uses, with the effects of caster level `at` (its area is that of MAX_LEVEL at most): a scripted missile."""
    build = build or ('ds1' if game == 'psi' else game)
    table, area, _ = GAMES[game]
    detonate = game == 'psi' and sid == 139 and build == 'ds1' and not shrapnel
    name, kind, level, rng, levelled, effects = table[sid]
    last = DS2_MAX_LEVEL if game == 'ds2' else MAX_LEVEL
    scales = levelled or (game == 'ds2' and sid in DS2_RANGE_PER_LEVEL)
    levels = [at] if at else range(1, last + 1) if scales else [1]
    hdr = bytearray(0x72)
    hdr[0:8] = b'SPL V1  '
    struct.pack_into('<ii', hdr, 0x08, name_ref, name_ref)
    struct.pack_into('<H', hdr, 0x1c, kind)
    if game == 'ds2' and sid in DS2_WEATHER:
        struct.pack_into('<H', hdr, 0x25, WEATHER_SCHOOL)
    if game == 'psi' or game == 'mons' and sid in MONS_PSI:   # secondary type: psionic-immune monsters block it
        hdr[0x27] = PSI_SECTYPE                                # (actors.py, 0xCD Protection:SecondaryType)
    if game == 'ds2' and sid in DS2_TURNABLE:
        hdr[0x27] = TURNABLE_SECTYPE
    if at:
        hdr[0x27] = MISSILE_SECTYPE
    struct.pack_into('<I', hdr, 0x34, level)
    struct.pack_into('<H', hdr, 0x38, 1)
    struct.pack_into('<ii', hdr, 0x50, desc_ref, desc_ref)
    exts, feats = b'', b''
    nfeat = 0
    for lv in levels:
        if game == 'psi' and sid in PSI_ATTACK:
            own = psi_defence_fx(sid)
        elif game == 'mons' and sid in MONS_PSI:
            # Even stat chance 0 lets roll 0 through. A resisted Blast only marks the defence payment.
            own = [_psi_attack_mark()] if resisted else psi_defence_fx(sid, mons_resref(sid) + 'H')
        else:
            own = effects(min(lv, DS2_DAMAGE_LEVEL) if game == 'ds2' and sid in DS2_LEVEL_DAMAGE else lv)
        if detonate:
            # 146 mode 1 launches the original burst (including hit FX) at the victim.
            # 82 installs the item check just on that actor, in the unused SCR_RESERVED.
            fx = [feature(dict(op=op, res=res, p1=0, p2=mode, timing=1, dur=0, resist=NO_RESIST), level)
                  for op, res, mode in [(146, 'DSSHRAP', 1), (82, 'DSDETON', 3)]]
        else:
            # DS2 also builds DS1 psionics, whose ids can overlap DS2 spells.
            hit = [] if build == 'ds2' and game != 'ds2' else hit_effects(sid, build)
            fx = [feature(e, level) for e in hit + own]
        ext = bytearray(0x28)
        if game == 'mons' and sid in MONS_SELF or game == 'ds2' and sid in DS2_SELF_AREA:
            ext[0], ext[0x0c], ext[0x0d] = 1, 5, 0                # standard, the caster (its area around it)
        elif sid in area and not detonate:
            ext[0], ext[0x0c], ext[0x0d] = 1, 4, 0                # standard, target a point
        elif sid in {'ds2': DS2_SELF, 'psi': PSI_SELF}.get(game, SELF):
            ext[0], ext[0x0c], ext[0x0d] = 1, 5, 0                # standard, the caster
        elif (game, sid) in (('ds1', 136), ('ds2', 204)):
            ext[0], ext[0x0c], ext[0x0d] = 1, 3, 1                # standard, a dead actor (BG2's Raise Dead)
        else:
            ext[0], ext[0x0c], ext[0x0d] = 1, 1, 1                # standard, target living actor, 1 target
        struct.pack_into('<H', ext, 0x02, 2)                      # location: spell
        caster_level = lv if scales else 2 * level - 1          # one header: the first level that casts it
        struct.pack_into('<HHH', ext, 0x0e, ie_range(sid, caster_level, game), 1 if at else lv, level)   # range, level, cast time
        struct.pack_into('<HH', ext, 0x1e, len(fx), nfeat)
        if shrapnel:
            # Only the primary actor receives the missile. Its secondary burst stays instant.
            projectile = pro_value(projectiles().index(pro_key(sid, lv, game))) + 1
        elif game == 'ds2' and at and sid in FIREBALL_MISSILES:
            projectile = missile_ids()[8105] + 1
        else:
            pro_level = min(lv, MAX_LEVEL) if at else lv if levelled else 1
            projectile = projectile_value(sid, pro_level, game, build)
        struct.pack_into('<H', ext, 0x26, projectile)   # 1: none (instant)
        exts += bytes(ext)
        feats += b''.join(fx)
        nfeat += len(fx)
    cast = []
    if build == 'ds1' and not shrapnel and sid in DS1_CAST:
        oid, sound = DS1_CAST[sid]
        for op, res in [(215, hit_fx_name(oid)), (174, f'D1S{sound:03d}')]:
            cast.append(feature(dict(op=op, tgt=1, p1=0, p2=0, timing=1, dur=0, res=res), level))
    struct.pack_into('<IHIHH', hdr, 0x64, 0x72, len(levels), 0x72 + len(exts), nfeat if cast else 0, len(cast))
    feats += b''.join(cast)
    return bytes(hdr) + exts + feats


def write_mons(ovr, strref):
    """DS2's monster powers (MONS) as DSMN<id>.SPL innate spells into `ovr` (after write(..., 'ds2'), whose
    projectl.ids lists their areas)."""
    for pid, row in MONS.items():
        text = f"{row[0]}\n\nA power DS2 monsters use."
        open(os.path.join(ovr, mons_resref(pid) + '.SPL'), 'wb').write(
            spl(pid, strref(row[0]), strref(text), 'mons', 'ds2'))
    # ovr26+0x61D: 2d4 fire each combat turn. Average the 2d4 rounds and block overlapping burns.
    burn = [dmg(2, 4, kind='fire', timing=4, delay=i * ROUND) for i in range(1, 6)]
    open(os.path.join(ovr, 'DSMN297B.SPL'), 'wb').write(sub_spl(-1, burn, 1))
    for pid in MONS_PSI:     # the effects the psionic defence lets through (psi_defence_fx's hit)
        name = MONS[pid][0]
        open(os.path.join(ovr, mons_resref(pid) + 'Z.SPL'), 'wb').write(
            spl(pid, strref(name), strref(f"{name}\n\nA power DS2 monsters use."), 'mons', 'ds2', resisted=True))
        open(os.path.join(ovr, mons_resref(pid) + 'H.SPL'), 'wb').write(sub_spl(-1, MONS[pid][5](1), 1))
    return len(MONS)


SPEC_SILENCE, SPEC_AREA = 2, 32     # splspec.2da flags (GemRB docs/en/Tables/splspec.txt)


def splspec_flags(b):
    """the splspec.2da flags of SPL bytes `b`. SPEC_SILENCE: an innate (psionic or monster power) works for a silenced
    creature: DS's Can't Cast stops spells only (DS2 DSUN.EXE file 0x84E94 kind 4, asked for ids below 235; a power
    has its own check, 0x580:0x2A). SPEC_AREA: for a spell with a single target the engine then drops a click on bare
    ground; without it the cast is spent on nothing (GameControl::PerformSelectedAction)."""
    heads = struct.unpack_from('<I', b, 0x64)[0]
    targets = {b[heads + 0x28 * i + 0x0c] for i in range(struct.unpack_from('<H', b, 0x68)[0])}
    return ((SPEC_SILENCE if struct.unpack_from('<H', b, 0x1c)[0] == INNATE else 0) |
            (SPEC_AREA if targets == {1} else 0))


def write_splspec(ovr):
    """splspec.2da from the port's SPLs (DS*.SPL) in `ovr`; run it after every SPL is written. Without the table GemRB
    takes every flag as set for every spell: no cast at bare ground, and Silence stops nothing. Returns its rows."""
    rows = []
    for f in sorted(os.listdir(ovr)):
        name, ext = os.path.splitext(f.upper())
        if ext == '.SPL' and name.startswith(('DS', 'DI')):  # includes item targeting headers
            with open(os.path.join(ovr, f), 'rb') as fh:
                flags = splspec_flags(fh.read())
            if flags:
                rows.append(f'{name:<8} {flags:<6} 0       0')
    assert rows, 'splspec.2da without a row is loaded again at every lookup'
    with open(os.path.join(ovr, 'splspec.2da'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(['2DA V1.0', '0', '         FLAGS  AMOUNT  BONUS_LIMIT', *rows]) + '\n')
    return len(rows)


def describe(sid, game='ds1'):
    name, kind, level, *_ = GAMES[game][0][sid]
    what = DESCS[sid] if game == 'ds1' and sid in DESCS else f"A spell {game.upper()} creatures cast."
    if game == 'ds2' and GAMES[game][0][sid][5] is NONE:
        what = "This spell has no effect yet."
    if game == 'ds2' and sid == 7:
        what = "Reflects Confusing Gaze for 2 rounds plus 1 round per caster level."
    if game == 'ds2' and sid == 47:
        what = "Reflects the next single-target level 1-3 spell from another caster this fight."
    if game == 'ds2' and sid == 81:
        what = "Doubles your current and maximum hit points and prevents spellcasting for 1 round per level."
    if game == 'ds2' and sid == 166:
        what = "Dismisses a summoned creature."
    if game == 'ds2' and sid == 169:
        what = "The first attacker to hit the recipient must save against spells or panic for 3 rounds."
    if game == 'ds2' and sid == 182:
        what = "Extinguishes ongoing burns on creatures in the area."
    if game == 'ds2' and sid in (185, 186):
        what = ("Gain +6 to saves" if sid == 185 else "On a failed spell save, lose saves") + (
            " against magical storms and winds for 6 turns per level.")
    if game == 'ds2' and sid == 198:
        what = "Improves Armor Class by 7 against summons for 1 round per level or until you hit a summon."
    if game == 'ds2' and sid == 43:
        what = ("For 2 rounds plus 1 round per level, you take half damage from fire and cold. "
                "Nearby attackers take 1d8 fire damage when they hit you.")
    return f"{name}\n\n{'Wizard' if kind == WIZARD else 'Priest'} spell, level {level}. {what}"


def dispel_evil_eff(op, p1, p2, bonus=0, res=b''):
    """EFF V2 for Dispel Evil. ACVsCreatureType reads the bonus from
    Parameter3 (absent from SPL V1). Weapon effects also require an EFF."""
    data = bytearray(0x110)
    data[:16] = b'EFF V2.0' * 2
    struct.pack_into('<5I', data, 0x10, op, 2, 5, p1, p2)
    struct.pack_into('<H', data, 0x24, 1)
    struct.pack_into('<H', data, 0x2c, 100)
    struct.pack_into('<8s', data, 0x30, res)
    struct.pack_into('<I', data, 0x60, bonus)
    struct.pack_into('<I8s', data, 0x90, 2, b'DSSP198')
    return data


def write(ovr, strref, game='ds1'):
    """the game's spell files into `ovr`: DS1's (SPELLS) or DS2's (DS2_SPELLS, keyed by DS2 SPIN id)."""
    table = GAMES[game][0]
    if game == 'ds2':
        # 177 special 1 puts 219 itself on the wearer. SEX 6 matches the
        # same summons as splprot 68 on the outgoing weapon hit.
        with open(os.path.join(ovr, 'D2AC198.EFF'), 'wb') as f:
            f.write(dispel_evil_eff(219, 6, 7, bonus=7))
        with open(os.path.join(ovr, 'D2HIT198.EFF'), 'wb') as f:
            f.write(dispel_evil_eff(326, 0, 68, res=b'D2END198'))
        # DS2.EXE 0x5D1D1 returns the hit as fire. HitBy supplies no amount or
        # weapon class, so use a sword-sized roll and restrict it to close hits.
        with open(os.path.join(ovr, 'DSFIRE43.SPL'), 'wb') as f:
            f.write(sub_spl(-1, [dmg(1, 8, kind='fire')], 4, kind=WIZARD, hit_range=4))
        with open(os.path.join(ovr, 'dswizard.2da'), 'w', encoding='utf-8', newline='\r\n') as f:
            f.write('2DA V1.0\n0\n         LEVEL\n')
            for sid in sorted(table):
                if table[sid][1] == WIZARD:
                    f.write(f'{resref(sid)} {table[sid][2]}\n')
        with open(os.path.join(ovr, 'dspriest.2da'), 'w', encoding='utf-8', newline='\r\n') as f:
            f.write('2DA V1.0\n0\n         LEVEL MASK\n')
            for sid, mask in DS2_PRIEST_BOOK.items():
                f.write(f'{resref(sid)} {table[sid][2]} {mask}\n')
    for sid in table:
        open(os.path.join(ovr, resref(sid) + '.SPL'), 'wb').write(
            spl(sid, strref(table[sid][0]), strref(describe(sid, game)), game))
    rows = ['IDS V1.0']
    for i, (name, *params) in enumerate(projectiles(game)):
        open(os.path.join(ovr, name + '.PRO'), 'wb').write(pro(*params, game=game))
        value = pro_value(i)
        assert value not in (MELEE_PRO, WEAPON_PRO[1]), 'area projectile overlaps a weapon row'
        rows.append(f'{value} {name}')
    rows.append(f'{WEAPON_PRO[1]} {WEAPON_PRO[0]}')
    open(os.path.join(ovr, WEAPON_PRO[0] + '.PRO'), 'wb').write(weapon_pro())
    if game == 'ds2':
        from translate.core import missile_name
        for oid, index in missile_ids().items():
            name = missile_name(oid)
            rows.append(f'{index} {name}')
            open(os.path.join(ovr, name + '.PRO'), 'wb').write(missile_pro(oid, name))
            if oid != 8105:
                open(os.path.join(ovr, name + '.SPL'), 'wb').write(sub_spl(-1, [], 1, index + 1))
    elif game == 'ds1':
        bam, vvc = bolt_art()
        open(os.path.join(ovr, 'D1BOLT.BAM'), 'wb').write(bam)
        open(os.path.join(ovr, 'D1BOLT.VVC'), 'wb').write(vvc)
        for sid, (name, _, _) in DS1_FLIGHT.items():
            rows.append(f'{projectile_value(sid, 1) - 1} {name}')
            open(os.path.join(ovr, name + '.PRO'), 'wb').write(flight_pro(sid))
    open(os.path.join(ovr, 'projectl.ids'), 'w', encoding='utf-8', newline='\r\n').write('\n'.join(rows) + '\n')
    open(os.path.join(ovr, 'damage.2da'), 'w', encoding='utf-8', newline='\r\n').write(damage_2da())
    open(os.path.join(ovr, 'cgtable.2da'), 'w', encoding='utf-8', newline='\r\n').write(cgtable_2da())
    for name in HIT_SOUNDS + WEAPON_SOUNDS:
        open(os.path.join(ovr, name + '.wav'), 'wb').write(silent_wav())
    if game == 'ds1':
        with open(os.path.join(ovr, 'DSSHRAP.SPL'), 'wb') as f:
            f.write(spl(139, -1, -1, 'psi', shrapnel=True))
        for sid, oids in SUMMONED.items():
            if len(oids) > 1:
                for oid in oids:
                    open(os.path.join(ovr, summon_sub(oid) + '.SPL'), 'wb').write(
                        summon_spl(sid, oid, strref(SPELLS[sid][0])))
    elif game == 'ds2':
        pulse = sub_spl(-1, [apply_if(SPLPROT_ANY, 0, 'D2WARD')], 4, projectile_value(183, 1, 'ds2'))
        open(os.path.join(ovr, 'D2PULSE.SPL'), 'wb').write(pulse)
        for name, fx in {**cond_spls(), **ds2_subs(), **request_subs()}.items():
            reach = 100 if name == 'D2FRIGHT' else None
            open(os.path.join(ovr, name + '.SPL'), 'wb').write(sub_spl(-1, fx, 1, hit_range=reach))
        for name, b in missile_spls().items():
            open(os.path.join(ovr, name + '.SPL'), 'wb').write(b)
    raise_id = 136 if game == 'ds1' else 204
    raise_spell = table[raise_id]
    for name, fx in raise_spls(raise_id).items():
        open(os.path.join(ovr, name + '.SPL'), 'wb').write(sub_spl(strref(raise_spell[0]), fx, raise_spell[2]))
    open(os.path.join(ovr, FREE_RAISE + '.SPL'), 'wb').write(sub_spl(-1, FREE_RAISE_FX, 5))
    for name, fx in item_subs(game).items():
        open(os.path.join(ovr, name + '.SPL'), 'wb').write(sub_spl(-1, fx, 1))
    for name, fx in psi_subs().items():
        open(os.path.join(ovr, name + '.SPL'), 'wb').write(sub_spl(-1, fx, 1))
    open(os.path.join(ovr, UNSUMMON_FLASH + '.bam'), 'wb').write(blank_bam())
    return len(table)


# GemRB's unsummon (EffectQueue::CreateUnsummonEffect) plays Resource3 of the opcode 67 effect, else the BG2
# flash SPGFLSH1; an SPL feature block has no Resource3, so every timed summons ends with it. DS1 has none and
# shows nothing when a summons ends (ds1-scroll-spell-scenarios): a one-pixel clear BAM, so it is found.
UNSUMMON_FLASH = 'SPGFLSH1'


def blank_bam():
    """a BAM of one transparent 1x1 frame."""
    import numpy as np
    from ie import formats as F
    return F.write_bam([(np.zeros((1, 1), np.uint8), 0, 0)], [[0]], [(0, 0, 0)] * 256)


# GemRB's damage hit animations (Actor::PlayDamageAnimation), one row per damage level in its order: without a
# damage.2da (no unhardcoded/darksun) it falls back to BG2's BLOOD*, SPFIRIMP, SPBURN, SPSHKIMP, SPSPARKS, SHACID,
# SPDUSTY2, none of which DS1 has (task spell-hit-animations). '*' plays none.
DAMAGE_ROWS = ['CRIT', 'SMALL', 'MEDIUM', 'LARGE', 'FIRES', 'FIREM', 'FIREL', 'SPARKS', 'SPARKM', 'SPARKL',
               'ICES', 'ICEM', 'ICEL', 'ACIDS', 'ACIDM', 'ACIDL', 'DISINTS', 'DISINTM', 'DISINTL']
# hit sounds GemRB names in code (Actor::PlayHitSound): FIRE for fire damage, HIT_05 electricity, HIT_06 cold,
# HIT_07 magic (Magic Missile). Short silent stand-ins, so GemRB finds them instead of logging a missing sound.
HIT_SOUNDS = ['FIRE', 'HIT_05', 'HIT_06', 'HIT_07']
# DSUN.EXE skips the miss cue on a hit (DS1 0x58A44 sound 7, DS2 0x5D157 sound 99).
# GemRB requests piercing, slashing, crushing and missile hits by armor level (0..3).
WEAPON_SOUNDS = [f'HIT_0{kind}{armor}' for kind in range(1, 5) for armor in 'ABCD']


def damage_2da():
    rows = ['2DA V1.0', '*', '        MAIN      SPARKS    GRADIENT BLEND']
    rows += [f'{r:<8}*         *         -1       0' for r in DAMAGE_ROWS]
    return '\n'.join(rows) + '\n'


# GemRB's casting glows and sounds (SPLImporter GetCGSound, Spell::AddCastingGlow), indexed by the SPL's casting
# graphics word (+0x22, 0 in ours). Without our table it loads unhardcoded/shared/cgtable.2da, whose row 0 SOUND '*'
# reads as 0, so every cast looked up CHA_sm00 (CastingSounds + EnhancedCastingSounds in our gemrb.ini; task
# cha-sm00-sound-warning). DS1 has no IE casting glows or sounds: one '*' glow, SOUND -1 (none), '*' hit per row.
CG_ROWS = ['UNUSED0', 'UNUSED1', 'UNUSED2', 'UNUSED3', 'UNUSED4', 'UNUSED5', 'UNUSED6', 'UNUSED7', 'UNUSED8',
           'NECROMANCY', 'ALTERATION', 'ENCHANTMENT', 'ABJURATION', 'ILLUSION', 'CONJURATION', 'INVOCATION',
           'DIVINATION']


def cgtable_2da():
    rows = ['2DA V1.0', '*', '            RESREF    SOUND  EFFECT']
    rows += [f'{r:<12}*         -1     *' for r in CG_ROWS]
    return '\n'.join(rows) + '\n'


def silent_wav(ms=50, rate=22050):
    import io
    import wave
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b'\0\0' * (rate * ms // 1000))
    return buf.getvalue()


def parse(b):
    """header fields and [(level required, range, [feature dict], target, projectile, [hit effect dict])] of an
    SPL V1 (for the selftest); the hit visual and sound (opcodes 215, 174) are left out of the feature list."""
    kind, = struct.unpack_from('<H', b, 0x1c)
    level, = struct.unpack_from('<I', b, 0x34)
    eo, en, fo = struct.unpack_from('<IHI', b, 0x64)
    heads = []
    for i in range(en):
        x = eo + 0x28 * i
        tgt, = struct.unpack_from('<B', b, x + 0x0c)
        rng, req = struct.unpack_from('<HH', b, x + 0x0e)
        proj, = struct.unpack_from('<H', b, x + 0x26)
        cnt, idx = struct.unpack_from('<HH', b, x + 0x1e)
        fx, hit = [], []
        for j in range(idx, idx + cnt):
            f = struct.unpack_from('<HBBiiBBIBB8siiiiI', b, fo + 0x30 * j)
            e = dict(op=f[0], target=f[1], p1=f[3], p2=f[4], timing=f[5], resist=f[6], n=f[11], sides=f[12], save=f[13],
                     half=f[15] >> 16, res=f[10].rstrip(b'\0').decode(), dur=f[7], prob=(f[8], f[9]))
            (hit if e['op'] in (174, 215) else fx).append(e)
        heads.append((req, rng, fx, tgt, proj, hit))
    return kind, level, heads


def _ds1_exe():
    """DS1's DSUN.EXE bytes, or None when no DS1 install is found."""
    try:
        from paths import DS1_DATA
        return open(os.path.join(DS1_DATA, 'DSUN.EXE'), 'rb').read()
    except (ImportError, OSError):
        return None


def ds2_catalogue():
    """{DS2 SPIN id: (level, dice text, effect code, area text, target, duration text)} from the opends DS2
    spell catalogue."""
    import re
    import paths
    out = {}
    for line in open(os.path.join(paths.REF, 'opends', 'docs', 'catalogues', 'spell-catalogue-ds2.md'),
                     encoding='utf-8'):
        c = [x.strip() for x in line.split('|')]
        if len(c) > 9 and re.fullmatch(r'\d+', c[1]):
            out[int(c[1])] = (c[2], c[8].split(' [')[0], int(c[11]), c[6], c[7], c[5])
    return out


def ds2_condition_name(exe, code):
    """the name DS2's DSUN.EXE gives effect code `code` (its condition name table, 31 bytes a name)."""
    at = DS2_CONDITION_NAMES + DS2_CONDITION_SIZE * (code - DS2_CONDITION_FIRST)
    return exe[at:at + DS2_CONDITION_SIZE].split(b'\0')[0].decode('latin-1')


def ds2_range_per_level(resource, sid):
    """the DS range per caster level of DS2 spell `sid`: its RESOURCE.GFF power record's byte 3."""
    return resource[DS2_POWER_TABLE + DS2_POWER_SIZE * (sid - 1) + 3]


def ds2_duration(resource, sid, level):
    """DS2's condition duration of spell `sid` for a caster of `level`, as DS2 DSUN.EXE ovr24+0x1E81 computes it
    (dice averaged): unit (record +7) * (NdS (+4) + per level (+5) * (level + bonus (+0x1E bits 4-7)) / levels a
    step (+0x1D bits 0-2, at least 1)), at most 32767; unit -9999 is returned as is (no timer). The caller
    (ovr10+0xF24) adds the condition with any value: < 0 gives -value charges (ovr24+0x1821), 0 a timer due at
    once (task ds2-spell-durations-exe)."""
    rec = resource[DS2_POWER_TABLE + DS2_POWER_SIZE * (sid - 1):][:DS2_POWER_SIZE]
    unit, = struct.unpack_from('<h', rec, 7)
    if unit == PERMANENT:
        return PERMANENT
    n, s = rec[4] & 15, rec[4] >> 4
    per, = struct.unpack_from('<H', rec, 5)
    bonus = ((rec[0x1E] >> 4) ^ 8) - 8
    total = unit * (n * (s + 1) // 2 + per * (max(1, level) + bonus) // max(1, rec[0x1D] & 7))
    return min(total, 32767)


# DS2 DSUN.EXE's area templates (task ds2-area-template-trace): 18-byte rows at file 0x47110 (segment-table entry
# 0x3d0 = segment 0x41F1), indexed by the power record's signed byte +0x17 (-1 none). The area size routine (file
# 0x92115, DS1's 8BEB:086F) is record area (+9 word) + per level (+0xB) * level, doubled for a circle, 8 for
# targets 3, 4, 5, 7, 8; the area routine (file 0x921c3, DS1's 8BEB:092D) takes, for target 2, the distance
# between the two points it is given instead (file 0x922e8: centre their midpoint, direction one to the other).
# Row layout as DS1's (yuan-ti dsun-exe-reference "Areas"): +0 word the spell record index, +2 kind, +5 bits 2-3
# shape (0 line, 1 circle, 2 cone), +6 high nibble a turn in sixteenths, +7 / +8 signed width / length factors,
# +0xA..+0xC a field's time.
DS2_AOE_TABLE, DS2_AOE_ROW = 0x47110, 18


def ds2_template(exe, resource, sid):
    """DS2 spell `sid`'s power record target, area (base, per level) and area template row fields
    {index, rec, kind, shape, turn, w, l, dice, sides, per_level, unit}, or None without a template."""
    rec = resource[DS2_POWER_TABLE + DS2_POWER_SIZE * (sid - 1):][:DS2_POWER_SIZE]
    area, per, target, index = struct.unpack_from('<HBB', rec, 9) + struct.unpack_from('<b', rec, 0x17)
    if index < 0:
        return None
    row = exe[DS2_AOE_TABLE + DS2_AOE_ROW * index:][:DS2_AOE_ROW]
    r, kind = struct.unpack_from('<hB', row, 0)
    w, l = struct.unpack_from('<bb', row, 7)
    unit, = struct.unpack_from('<h', row, 0xC)
    return dict(target=target, area=(area, per), index=index, rec=r, kind=kind, shape=(row[5] >> 2) & 3,
                turn=row[6] >> 4, w=w, l=l, dice=row[0xA] >> 2, sides=row[0xB] & 15, per_level=row[0xB] >> 4,
                unit=unit)


def ds2_template_shape(t, level):
    """the port's (shape, size, thickness) for DS2 template fields `t` (ds2_template) at caster level `level`.
    A wall's two points are taken as its record area apart (the port casts at one point). Circle: 'B' of radius
    size / 2 (a wall's size is the distance; else doubled, so the area); cone: 'C' of the area; a line not turned
    from the line of fire: 'L', its width across and length along the facing; else 'W', its extent across and
    along it (a target-2 line runs from one point to the other, across the facing, before its turn)."""
    s = t['area'][0] + t['area'][1] * level
    if t['shape'] == 1:
        return 'B', s // 2 if t['target'] == 2 else s, 0
    if t['shape'] == 2:
        return 'C', s, 0
    w, l = t['w'], t['l']
    width, length = (s, l * s // w if l > 0 else -l) if w > 0 else (-w, s)
    across_turned = (t['turn'] % 8 == 4) != (t['target'] == 2)   # the box's length runs across the facing
    if not across_turned and t['target'] != 2:
        return 'L', width, length   # the port's 'L' is LINE_LENGTH widths long; a 2:2 template is a square
    return ('W', length, width) if across_turned else ('W', width, length)


def ds2_template_rounds(t, level):
    """rounds a DS2 template's field stays (dice averaged; its time is in seconds, 60 a round)."""
    return (t['dice'] * (t['sides'] + 1) // 2 + t['per_level'] * level) * t['unit'] // 60


PERMANENT = -9999
# DS2 DSUN.EXE code read by task ds2-spell-durations-exe (file offset: bytes)
DS2_EXE_SITES = {
    0x7E2F0 + 0x1FC5: '807e080a7604c646080a',  # clamp damage roll level to ten
    0x843C0: '26f6470108',  # Blinking
    0x8436E: '26f6470580',  # Immune to Missiles
    0x86820: '666801000400',  # Conjure Elemental
    0x86930: '61346b3470346634',
    0x7E2F0 + 0x1EC9: '26817f07f1d8',          # ovr24+0x1EC9 duration: cmp [record+7], -9999
    0x7E2F0 + 0x17B6: '66817e0ef1d8ffff',      # ovr24+0x17B6 add condition: -9999 sets no timer, < 0 charges
    0x5B5B0: '662683065b033c9a34030001',  # ovr4+0xC90 combat round: clock += 60, then the timer poll
    0x5D1DC: '6a26ff3606429a20000806',         # Fire Shield: target has condition 38 -> hit the attacker
    0x66577: '666801000800',                      # Aid: 1d8 extra hit points
    0x664d7: '268b0705fbff',                      # Altruism: the caster keeps 5 HP
    0x66671: 'c746d6411b',                        # Spiritual Hammer: RDFF 6977
    0x66643: '66680f27feff57666801006002',        # Stone Shape: RDFF 608
    0x661a0: '6a5b',                              # Remove Paralysis: 91 Slowed first
    0x85c40: '6a06',                              # Barkskin: level of condition 6
    0x85c4d: 'bb0400',                            # Barkskin: / 4
    0x85c0f: 'b80500',                            # Magical Vestments: 5 - ...
    0x5c526: '6a21',                              # Entranced: the AI skips its caster
    0x85963: 'f646fe01740383ee04',                # Hesitating: initiative - 4
    0x85a81: 'f646e50174756a48',                  # Prayer: to hit
}


def selftest_ds2_exe():
    """DS2_EFF and DS2_RANGE_PER_LEVEL against the catalogue and the DS2 install (task ds2-spell-effects)."""
    import paths
    from gff import game_file
    bad = []
    cat = ds2_catalogue()
    for sid, code in DS2_EFF.items():
        if cat[sid][2] != code:
            bad.append(f'ds2 {sid}: effect code {code} vs catalogue {cat[sid][2]}')
    for sid in DS2_SPELLS:     # a condition spell with no DS2_EFF entry is one not yet ported
        if cat[sid][2] and sid not in DS2_EFF:
            bad.append(f'ds2 {sid}: effect code {cat[sid][2]} not in DS2_EFF')
    try:
        exe = open(game_file(paths.DS2_DATA, 'DSUN.EXE'), 'rb').read()
        resource = open(game_file(paths.DS2_DATA, 'RESOURCE.GFF'), 'rb').read()
    except (OSError, AttributeError):
        return bad                                        # no DS2 install
    for sid, expected in DS2_HIT_FX.items():
        offset = DS2_POWER_TABLE + DS2_POWER_SIZE * (sid - 1)
        oid, snd, index = struct.unpack_from('<hBb', resource, offset + 0x14)
        if oid == -1 and index >= 0:
            oid, = struct.unpack_from('<h', exe, DS2_AOE_TABLE + DS2_AOE_ROW * index + 3)
        actual = (None if oid == -1 else oid, None if snd == 255 else snd)
        if actual != expected:
            bad.append(f'ds2 {sid}: hit {expected} vs data {actual}')
    start = 0x5200 + 0x41F10 + 0x7D3 + 115
    if exe[start:start + 116] != DS2_SPHERES:
        bad.append('DS2 priest sphere table differs from DSUN.EXE')
    # one condition: Charm Person's 20 is DS2's 'Controlled'; Grease's 66 'Cannot Move'; Haste's 42 'Hasted'
    for code, want in ((20, 'Controlled'), (66, 'Cannot Move'), (42, 'Hasted'), (5, 'Armor'), (1, 'Acid'),
                       (2, 'Adrenalin Control')):
        if ds2_condition_name(exe, code) != want:
            bad.append(f'ds2 condition {code}: DS2.EXE says {ds2_condition_name(exe, code)!r}, not {want!r}')
    for sid in DS2_SPELLS:
        got = ds2_range_per_level(resource, sid)
        if got != DS2_RANGE_PER_LEVEL.get(sid, 0):
            bad.append(f'ds2 {sid}: range per level {DS2_RANGE_PER_LEVEL.get(sid, 0)} vs RESOURCE.GFF {got}')
        rng, = struct.unpack_from('<h', resource, DS2_POWER_TABLE + DS2_POWER_SIZE * (sid - 1) + 1)
        if rng != DS2_SPELLS[sid][3]:
            bad.append(f'ds2 {sid}: range {DS2_SPELLS[sid][3]} vs RESOURCE.GFF {rng}')
    for at, want in DS2_EXE_SITES.items():
        if exe[at:at + len(want) // 2].hex() != want:
            bad.append(f'ds2 exe {at:#x}: {exe[at:at + len(want) // 2].hex()} is not {want}')
    # durations (ds2-spell-durations-exe): Armor 8+L charges, Invisibility 1 charge, Charm no timer, the 0d0
    # conditions 0 (a timer due at once: the end of the round), Fire Shield 2+L rounds (60 a round)
    for sid, want in ((1, -13), (18, -1), (3, PERMANENT), (25, PERMANENT), (131, 0), (152, 0), (43, 7 * 60)):
        if ds2_duration(resource, sid, 5) != want:
            bad.append(f'ds2 {sid}: duration at level 5 {ds2_duration(resource, sid, 5)}, not {want}')
    subs = ds2_subs()
    for L in range(1, DS2_MAX_LEVEL + 1):
        for sid in (26, 36, 60, 197):
            for fx in DS2_SPELLS[sid][5](L):
                effect = subs[fx['res']][0] if sid == 60 else fx
                if effect['dur'] * 10 != ds2_duration(resource, sid, L):
                    bad.append(f'ds2 {sid}: duration at level {L}')
    # Hold Monster 64 (catalogue range 0): 15 a level, so a level 9 caster reaches (0 + 135) * 4 sixteenths
    if ds_range(64, 9, 'ds2') != 540:
        bad.append(f'ds2 Hold Monster range {ds_range(64, 9, "ds2")}')
    return bad


def selftest_ds2():
    """DS2_SPELLS against the catalogue and DS2.EXE's creature sets (task ds2-spell-spl)."""
    import re
    bad = []
    cat = ds2_catalogue()
    subs = ds2_subs()
    if {i for i in DS2_SPELLS if 'lvl' in cat[i][1]} != DS2_LEVEL_DAMAGE | {173}:
        bad.append('DS2 level-dependent damage records changed (173 is scripted)')
    if DS2_HIT_FX.keys() != DS2_SPELLS.keys():
        bad.append('DS2 hit table differs from spell list')
    expected = {9: [(215, 'D2E08002'), (174, 'D2S098')], 28: [(215, 'D2E08405'), (174, 'D2S110')],
                44: [(215, 'D2E08412'), (174, 'D2S110')]}
    for sid, (name, kind, level, rng, levelled, effects) in DS2_SPELLS.items():
        b = spl(sid, 1, 2, 'ds2')
        k, lv, heads = parse(b)
        if (struct.unpack_from('<H', b, 0x25)[0] == WEATHER_SCHOOL) != (sid - 1 in (0x20, 0x45, 0x3a, 0x5d)):
            bad.append(f'ds2 {sid}: wrong weather save school')
        if levelled or sid in DS2_RANGE_PER_LEVEL:
            if [(h[0], h[1]) for h in heads] != [(L, ie_range(sid, L, 'ds2')) for L in range(1, DS2_MAX_LEVEL + 1)]:
                bad.append(f'ds2 {sid}: wrong caster levels or ranges')
            if sid in DS2_LEVEL_DAMAGE and any(h[2] != heads[9][2] for h in heads[10:]):
                bad.append(f'ds2 {sid}: damage exceeds level 10')
            for L, head in enumerate(heads, 1):
                for fx in head[2]:
                    if fx['res'].startswith(('D2EL', 'D2GE', 'D2CRMB', 'DSPRAY', 'DSVAMP')) and fx['res'] not in subs:
                        bad.append(f'ds2 {sid} level {L}: missing {fx["res"]}')
        if sid in expected and any([(e['op'], e['res']) for e in h[5]] != expected[sid] for h in heads):
            bad.append(f'ds2 {name}: wrong hit visual or sound')
        if (k, lv) != (kind, level) or cat[sid][0] != str(level):
            bad.append(f'ds2 {sid} {name}: level {lv} vs catalogue {cat[sid][0]}')
        m = re.fullmatch(r'(\d+)d(\d+)', cat[sid][1])     # fixed dice: the first damage feature rolls them
        fx = [f for f in heads[0][2] if f['op'] == 12]
        if m and int(m[1]) and fx and (fx[0]['n'], fx[0]['sides']) != (int(m[1]), int(m[2])):
            bad.append(f'ds2 {sid} {name}: dice {fx[0]["n"]}d{fx[0]["sides"]} vs catalogue {cat[sid][1]}')
    made = missile_spls()
    bolt = parse(made['DSMC028A'])[2]                     # a scripted Fireball at 10 or more: 10d6, for any caster
    if len(bolt) != 1 or [(f['n'], f['sides']) for f in bolt[0][2] if f['op'] == 12] != [(10, 6)] or \
            missile_res(28, 20) != 'DSMC028A' or missile_res(44, 15) != 'DSMC0441' or max(map(len, made)) > 8:
        bad.append('ds2 scripted missiles')
    try:
        import creature_spells
        rules = creature_spells.CastRules('ds2')
    except OSError:
        rules = None                                      # no DS2 install: the set check needs DS2.EXE
    import ds1import
    for mapping, expected in ((ds1import.WIZARD, WIZARD), (ds1import.PRIEST, PRIEST)):
        for sid in mapping.values():
            if sid not in DS2_SPELLS or DS2_SPELLS[sid][1] != expected:
                bad.append(f'ds2 import {sid}: missing or wrong spellbook')
    if {e['res'] for fx in raise_spls(204).values() for e in fx if e['op'] == 206} != {'DSSP204'}:
        bad.append('DS2 failed resurrection must bar DSSP204')
    if rules:
        want = {i for s in rules.sets for i in s if rules.spell_info(i)[1] <= MAX_LEVEL}
        want |= DS2_ROSTER_BOOK | DS2_PARTY_BOOK | DS2_TRAP_SPELLS | set(ds1import.SPELLS.values())
        want.update(DS2_PRIEST_BOOK)
        want.add(69)  # preserver Training, page six
        want.add(81)  # Tenser's Transformation, Spellbook 31047
        want.add(87)  # Spellbook 31060
        want |= {73, 82, 85, 97, 100, 107}  # charged items
        if want != set(DS2_SPELLS):
            bad.append(f'ds2 sets vs DS2_SPELLS: missing {sorted(want - set(DS2_SPELLS))}, '
                       f'extra {sorted(set(DS2_SPELLS) - want)}')
        for sid in DS2_SPELLS:
            kind, lv = rules.spell_info(sid)
            if ((WIZARD if kind == 1 else PRIEST), lv) != DS2_SPELLS[sid][1:3]:
                bad.append(f'ds2 {sid}: DS2.EXE says type {kind} level {lv}')
    # DS2-only id: Cause Serious Wounds 172 (DS1 has none), priest 4, 2d9 magic, touch (28 sixteenths = 5)
    kind, level, heads = parse(spl(172, 1, 2, 'ds2'))
    f = heads[0][2][0]
    if (kind, level, heads[0][1], f['n'], f['sides'], f['p2']) != (PRIEST, 4, 5, 2, 9, DMG['magic']):
        bad.append('ds2 Cause Serious Wounds 172')
    # Charm Person 3 (ds2-spell-target-filters): persons only, opcode 5 param1 = GENERAL HUMANOID
    ch = [(e['op'], e['p1']) for h in parse(spl(3, 1, 2, 'ds2'))[2] for e in h[2] if e['op'] == 5]
    if not ch or set(ch) != {(5, GEN_HUMANOID)}:
        bad.append(f'ds2 Charm Person 3: charm effects {ch}, want opcode 5 param1 {GEN_HUMANOID} only')
    # the party book's DS1 namesakes (ds2-default-party-priest-books, ds2-level1-priest-spell-effects): the same
    # effects at every level, including Curse 117 (DS2 Cursed 22 and DS1 Cursed 12 both affect only to-hit).
    # Shillelagh 127 uses DS2's DI06975 instead of DS1's DI30024 (checked below).
    for d2, d1 in ((117, 71), (118, 72), (121, 75), (123, 77), (124, 78), (125, 79)):
        if [DS2_SPELLS[d2][5](L) for L in range(1, 10)] != [SPELLS[d1][5](L) for L in range(1, 10)]:
            bad.append(f'ds2 {d2} {DS2_SPELLS[d2][0]}: effects differ from DS1 {d1}')
    sh2 = parse(spl(127, 1, 2, 'ds2'))[2]
    if len(sh2) != DS2_MAX_LEVEL or not all([(e['op'], e['res'], e['dur']) for e in h[2]] ==
                                        [(111, DS2_SHILLELAGH_ITM, 6 * (4 + lv))] for lv, h in enumerate(sh2, 1)):
        bad.append(f'ds2 Shillelagh 127: want opcode 111 {DS2_SHILLELAGH_ITM} for 4+L rounds')
    # Check the emitted protections as well as whether their handlers return effects.
    gaze = parse(spl(7, 1, 2, 'ds2'))[2]
    if any([(e['op'], e['res'], e['dur']) for e in fx] != [(207, 'DSMN319', (2 + L) * ROUND)]
           for L, _, fx, *_ in gaze):
        bad.append('ds2 Gaze Reflection 7: want opcode 207 against DSMN319 for 2+L rounds')
    turning = parse(spl(47, 1, 2, 'ds2'))[2]
    if any([(e['op'], e['p1'], e['p2'], e['dur']) for e in fx] != [(228, 1, TURNABLE_SECTYPE, FIGHT)]
           for _, _, fx, *_ in turning):
        bad.append('ds2 Minor Spell Turning 47: want one opcode 228 charge for turnable spells')
    # Imports with unported handlers.
    stubs = {sid for sid, r in DS2_SPELLS.items() if not r[5](5)}
    if stubs != {6, 16, 56, 61, 67, 68}:
        bad.append(f'ds2 spells with no effect: {stubs}')
    subs = {**cond_spls(), **ds2_subs(), **psi_subs(), **raise_spls(204)}
    if 60 in DS2_AREA or 60 not in DS2_SELF:
        bad.append('ds2 Conjure Elemental must cast once on self, not on occupants of a point')
    for sid in DS2_PARTY_BOOK | DS2_PRIEST_BOOK.keys():
        for L in range(1, DS2_MAX_LEVEL + 1):
            lost = {e['res'] for e in DS2_SPELLS[sid][5](L) if e['op'] == 326} - set(subs)
            if lost:
                bad.append(f'ds2 {sid}: casts unwritten {sorted(lost)}')
    ac = [(DS2_SPELLS[130][5](L)[0]['p1'], DS2_SPELLS[153][5](L)[0]['p1']) for L in (1, 4, 7, 8)]
    if ac != [(6, 5), (5, 5), (5, 5), (4, 4)]:
        bad.append(f'ds2 Barkskin and Magic Vestment AC {ac}')
    # Compare Ice Storm mechanics with the same projectl.ids and game-specific hit FX.
    def mechanics(b):
        kind, level, heads = parse(b)
        return kind, level, [h[:5] for h in heads]

    # DS1 has one header at the first caster level (7), DS2 also scales the range.
    ice = mechanics(spl(44, 1, 2, 'ds2'))
    if (*ice[:2], [(1, *ice[2][6][1:])]) != mechanics(spl(46, 1, 2, build='ds2')):
        bad.append('ds2 Ice Storm 44 differs from DS1 Ice Storm 46')
    names = [p[0] for p in projectiles('ds2')]
    used = {h[4] for g in ('ds2', 'mons') for sid in GAMES[g][0] for h in parse(spl(sid, 1, 2, g, 'ds2'))[2]}
    ids = {pro_value(i) for i in range(len(names))}
    if WEAPON_PRO[1] in ids or len(ids) != len(names) or WEAPON_PRO[1] + 1 in used:
        bad.append('ds2 area projectiles overlap each other or the ranged weapon row')
    if MELEE_PRO + 1 in used or [pro_value(i) for i in (0, 76, 77)] != [1, 77, 79]:
        bad.append('a spell uses projectl.ids 78, the melee projectile')
    if 'DSPB160' not in names or len(set(names)) != len(names) or any(len(n) > 8 for n in names):
        bad.append(f'ds2 projectiles {names}')
    bad += selftest_ds2_walls(cat)
    return bad + selftest_ds2_exe()


def selftest_ds2_walls(cat):
    """the walls, chain and cloud (task ds2-spell-walls): shape, size and rounds against the catalogue, and
    the PROs GemRB reads."""
    import math
    import re
    import paths
    from gff import game_file
    bad = []
    try:
        exe = open(game_file(paths.DS2_DATA, 'DSUN.EXE'), 'rb').read()
        resource = open(game_file(paths.DS2_DATA, 'RESOURCE.GFF'), 'rb').read()
    except OSError:
        exe = None                                          # no DS2 install: the template check needs DS2.EXE
    # Check the projectile selected by each actual header, including spells sharing another record's template.
    # L and W both render as boxes. A/E/O specify sides independently of geometry.
    by_id = {pro_value(i) + 1: p for i, p in enumerate(projectiles('ds2'))}
    for sid in DS2_AREA if exe is not None else ():
        t = ds2_template(exe, resource, sid)
        if t is None:
            continue
        heads = parse(spl(sid, 1, 2, 'ds2'))[2]
        for L in range(1, DS2_MAX_LEVEL + 1):
            _, shape, *params = by_id[heads[min(L, len(heads)) - 1][4]]
            b = pro(shape, *params, game='ds2')
            wall = struct.unpack_from('<I', b, 0x2c)[0] & PEF_WALL
            depth, width = struct.unpack_from('<HH', b, 0x204)
            kind, across, along = ds2_template_shape(t, L)
            want = ('W' if kind == 'L' else kind, explosion_radius(kind, across), along * PX_PER_SIXTEENTH)
            got = ('W' if wall else 'C' if shape == 'C' else 'B', width, depth)
            if got != want:
                bad.append(f'ds2 {sid} level {L}: PRO {got} vs DS2.EXE template {t["index"]} {want}')
                break
            if sid in DS2_SQUARES:
                sides = {116: PAF_ALLIES, 117: PAF_ENEMIES, 138: PAF_ENEMIES}.get(sid, 0)
                skip = 0 if sid in (30, 116) else PSF_IGNORE_CENTER
                if (struct.unpack_from('<I', b, 0x200)[0], struct.unpack_from('<I', b, 0x0c)[0]) != (sides, skip):
                    bad.append(f'ds2 {sid}: square target filters')
                    break
    for sid in (12, 70, 94, 101, 209, 223):
        shape = DS2_AREA[sid][0]
        if exe is not None:
            t = ds2_template(exe, resource, sid)
            if t is None or t['rec'] != sid - 1:
                bad.append(f'ds2 {sid}: DS2.EXE template {t} is not its own')
                continue
            if shape == 'C' and round(2 * math.degrees(math.atan2(t['w'], 2 * t['l']))) != CONE_WIDTH:
                bad.append(f'ds2 {sid}: DS2.EXE cone {t["w"]}, {t["l"]} is not {CONE_WIDTH} degrees')
            for L in range(1, DS2_MAX_LEVEL + 1):
                field = ds2_template_rounds(t, L) if t['kind'] & 15 != 1 else 0   # a burst leaves no field
                if (field if field > 1 else 0) != lasting_rounds(sid, L, 'ds2'):   # 1 round: one pass
                    bad.append(f'ds2 {sid} level {L}: {lasting_rounds(sid, L, "ds2")} rounds vs DS2.EXE {field}')
                    break
        if sid == 12:  # catalogue says instant, field duration checked above
            continue
        d = re.fullmatch(r'(\d+)d(\d+)(?:\+(\d+)/lvl)? (rounds|turns)', cat[sid][5])
        for L in range(1, DS2_MAX_LEVEL + 1):
            rounds = (int(d[1]) * (int(d[2]) + 1) // 2 + int(d[3] or 0) * L) * (10 if d[4] == 'turns' else 1)
            if lasting_rounds(sid, L, 'ds2') != rounds:
                bad.append(f'ds2 {sid} level {L}: {lasting_rounds(sid, L, "ds2")} rounds vs {cat[sid][5]}')
                break
    # the level 2-4 priest spells: size and thickness only (their sides are the spell text's); Dust Cloud's rounds
    for sid in (131, 146, 156, 162, 174) if exe is not None else ():
        t = ds2_template(exe, resource, sid)
        for L in range(1, DS2_MAX_LEVEL + 1):
            got = (area_size(sid, L, 'ds2'), DS2_WALL_THICKNESS.get(sid, 0))
            if t['rec'] != sid - 1 or ds2_template_shape(t, L)[1:] != got:
                bad.append(f'ds2 {sid} level {L}: area {got} vs DS2.EXE {ds2_template_shape(t, L)}')
        if sid == 174 and ds2_template_rounds(t, 5) != lasting_rounds(sid, 5, 'ds2'):
            bad.append(f'ds2 Dust Cloud: {lasting_rounds(sid, 5, "ds2")} rounds vs {ds2_template_rounds(t, 5)}')
    def fields(sid, L):
        _, _, heads = parse(spl(sid, 1, 2, 'ds2'))
        h = heads[L - 1] if len(heads) > 1 else heads[0]
        name, *params = by_id[h[4]]
        b = pro(*params, game='ds2')
        return (name, h[3], struct.unpack_from('<I', b, 0x2c)[0], *struct.unpack_from('<HH', b, 0x204), *struct.unpack_from('<H', b, 0x210),
                b[0x216], struct.unpack_from('<H', b, 0x224)[0])
    if exe is not None:
        t = ds2_template(exe, resource, 131)
        angle = round(2 * math.degrees(math.atan2(t['w'], 2 * t['l'])))
        stench = fields(131, 5)
        if stench[5:7] != (TICKS_PER_ROUND, ds2_template_rounds(t, 5)):
            bad.append(f'ds2 Channel Stench: delay/count {stench[5:7]} vs DS2.EXE template {t}')
        if t['shape'] != 2 or stench[4] != explosion_radius('C', ds2_template_shape(t, 5)[1]) or stench[-1] != angle:
            bad.append(f'ds2 Channel Stench: projectile {stench} vs DS2.EXE template {t}')
    # name, target type, ext flags, trigger (along the facing), explosion radius (across), Delay, count, cone
    want = {(101, 3): ('DSPW1013', 4, PEF_WALL, 180, 1443, 90, 30, 0),    # 481 x 60 sixteenths, 3 turns
            (209, 2): ('DSPB2092', 4, 0, 0, 360, 90, 6, 0),               # a circle of 120, 6 rounds
            (223, 4): ('DSPW2234', 4, PEF_WALL, 300, 990, WALL_DELAY, 0, 0),  # 330 x 100, one pass
            (94, 1): ('DSPW0941', 4, PEF_WALL, 240, 480, 90, 7, 0),       # 160 x 80 for 7 rounds
            (70, 5): ('DSPC200', 4, 0, 0, 300, 0, 1, CONE_WIDTH)}         # Cone of Cold's at level 5
    for (sid, L), w in want.items():
        if fields(sid, L) != w:
            bad.append(f'ds2 {sid} level {L}: PRO {fields(sid, L)} vs {w}')
    return bad


def selftest():
    bad = []
    def check(what, ok):
        if not ok:
            bad.append(what)
    for sid in SPELLS:
        b = spl(sid, 100, 101)
        first, count = struct.unpack_from('<HH', b, 0x6e)
        hits = sum(len(h[2]) + len(h[5]) for h in parse(b)[2])
        check(f'{sid} casting block', (first, count) == ((hits, 2) if sid in DS1_CAST else (0, 0)))
        check(f'{sid} size', len(b) == 0x72 + struct.unpack_from('<H', b, 0x68)[0] * 0x28 +
              (hits + count) * 0x30)
    check('splspec flags: Magic Missile single target, Fireball none; the powers Detonate and Disintegrate '
          'work silenced',
          [splspec_flags(b) for b in (spl(9, 1, 2), spl(28, 1, 2), spl(139, 1, 2, 'psi'), spl(140, 1, 2, 'psi'))] ==
          [SPEC_AREA, 0, SPEC_SILENCE | SPEC_AREA, SPEC_SILENCE | SPEC_AREA])
    kind, level, heads = parse(spl(9, 1, 2))
    check('MM wizard level 1', (kind, level) == (WIZARD, 1))
    check('MM 9 headers', [h[0] for h in heads] == list(range(1, 10)))
    check('MM missiles 1,1,2,2,3..5', [len(h[2]) for h in heads] == [1, 1, 2, 2, 3, 3, 4, 4, 5])
    f = heads[0][2][0]
    check('MM 1d4+1 magic, no save', (f['op'], f['n'], f['sides'], f['p1'], f['p2'], f['save'], f['target']) ==
          (12, 1, 4, 1, DMG['magic'], 0, 2))
    check('MM range (720 + 120) * 4 sixteenths = 630', heads[0][1] == 630)
    check('Cause Light Wounds short reach 28 sixteenths = 5', parse(spl(73, 1, 2))[2][0][1] == 5)
    check('Ice Storm range at caster level 7 = 105', [h[1] for h in parse(spl(46, 1, 2))[2]] == [105])
    check('Cone of Cold range = its reach', [h[1] for h in parse(spl(59, 1, 2))[2]][:3] == [4, 8, 11])
    check('cone 103 degrees', struct.unpack_from('<H', pro('C', 40), 0x224)[0] == 103)
    check('MM hit: D1E08211 visual, D1S097 sound, every header',
          all([(e['op'], e['res']) for e in h[5]] == [(215, 'D1E08211'), (174, 'D1S097')] for h in heads))
    check('every DS1 spell and ported power has a hit effect', set(HIT_FX) == set(SPELLS) | set(PSIONICS))
    # the build extracts the FX objects and sounds of HIT_FX only
    check('ITEM_HIT_FX: its own ids, resources HIT_FX has', set(ITEM_HIT_FX) == set(ITEM_SPELLS['ds1']) - {249}
          and all({v[i] for v in ITEM_HIT_FX.values()} <= {v[i] for v in HIT_FX.values()} for i in (0, 1)))
    check('only imported DS2 spells share item ids', not ITEM_SPELLS['ds1'].keys() & SPELLS.keys()
          and ITEM_SPELLS['ds2'].keys() & DS2_SPELLS.keys() <= DS2_IMPORT.keys())
    check('imported spells keep their item effects', all(item_spl(i, 'ds2') == f'DSIT{i:03d}'
          and DS2_IMPORT[i][5](ITEM_LEVEL) == ITEM_SPELLS['ds2'][i][1](ITEM_LEVEL)
          for i in DS2_IMPORT.keys() & ITEM_SPELLS['ds2'].keys()))
    kind, level, heads = parse(spl(139, 1, 2, 'psi'))
    check('DS1 Detonate marks just the primary actor', heads[0][3:5] == (1, projectile_value(139, 1)) and
          [(e['op'], e['p2'], e['res']) for e in heads[0][2]] == [(146, 1, 'DSSHRAP'), (82, 3, 'DSDETON')])
    kind, level, heads = parse(spl(139, 1, 2, 'psi', shrapnel=True))
    check('Detonate: innate, 1d10 crushing burst of 40 at range 135, DS1 hit effects',
          (kind, level, len(heads)) == (INNATE, 1, 1) and heads[0][1] == 135 and len(heads[0][5]) == 2 and
          projectiles()[heads[0][4] - 2][0] == 'DSPB040' and
          [(e['op'], e['n'], e['sides'], e['save']) for e in heads[0][2]] == [(12, 1, 10, 0)])
    h2 = parse(spl(139, 1, 2, 'psi', 'ds2'))[2][0]
    check('Detonate in the DS2 build: DS2 projectl.ids, no DS1 hit effects',
          projectiles('ds2')[h2[4] - 2][0] == 'DSPB040' and h2[5] == [])
    _k, _l, heads = parse(spl(143, 1, 2, 'psi'))
    check('Control Body: charm 5 rounds, save vs death/poison, one actor',
          [(e['op'], e['save']) for e in heads[0][2]][-1] == (5, SAVE['poison']) and heads[0][3:5] == (1, 1))
    _k, _l, heads = parse(spl(144, 1, 2, 'psi'))
    check('Inertial Barrier: on the caster, opcode 83 against the weapon projectile',
          heads[0][3] == 5 and [(e['op'], e['p2']) for e in heads[0][2]][-1:] == [(83, WEAPON_PRO[1])])
    _k, _l, heads = parse(spl(147, 1, 2, 'psi'))
    fx = heads[0][2]
    check('Life Draining: damage k and 326 DSP147G<k> share band k, reach 5, DS1 hit effects',
          [(e['op'], e['target'], e['p1']) for e in fx[:6]] == [(12, 2, k) for k in range(1, 7)] and
          [(e['op'], e['res']) for e in fx[6:]] == [(326, f'DSP147G{k}') for k in range(1, 7)] and
          [e['prob'] for e in fx[:6]] == [e['prob'] for e in fx[6:]] and heads[0][1] == 5 and len(heads[0][5]) == 2)
    subs = psi_subs()
    check('DSP147G<k>: + k maximum HP on the user for the hour',
          all(subs[f'DSP147G{k}'] == [dict(op=18, p1=k, p2=0, timing=0, dur=HOUR, save=None, tgt=1)]
              for k in range(1, 7)))
    _k, _l, heads = parse(spl(148, 1, 2, 'psi'))
    check('Absorb Disease: 326 on the disease state casts DSP148G, then the cure (79, 321 x2)',
          [(e['op'], e['p1'], e['p2'], e['res']) for e in heads[0][2]][:2] ==
          [(326, DISEASE_STATE, SPLPROT_SPELLSTATE, 'DSP148G'), (79, 0, 0, '')] and
          all(e['target'] == 1 for e in [dict(e, target=e['tgt']) for e in subs['DSP148G']]))
    _k, _l, heads = parse(spl(157, 1, 2, 'psi'))
    check('Lend Health: user min HP 5 first, then TransferHP (999) to the target',
          [(e['op'], e['target'], e['p1']) for e in heads[0][2]] == [(208, 1, 5), (TRANSFER_HP_OP, 2, 999)] and heads[0][2][0]['p2'] == 1)
    check('State:Set writes special 1 (IsVariable: the spell-state mode)',
          struct.unpack_from('<H', feature(DISEASE_FX[1], 1), 0x2C)[0] == 1)
    bands = [e['prob'] for e in rolled(6, lambda k: buff(44, HOUR, p1=k))]
    check('rolled 1d6: six bands covering 0-99 once',
          sorted(v for hi, lo in bands for v in range(lo, hi + 1)) == list(range(100)))
    check('Flesh Armor: AC 10 - level, one header a level',
          [h[2][-1]['p1'] for h in parse(spl(155, 1, 2, 'psi'))[2]] == [10 - L for L in range(1, MAX_LEVEL + 1)])
    check('no Psychometabolism power is a stub', all(PSIONICS[s][5](1) for s in range(145, 159)))
    check('no Telepathy power is a stub', all(PSIONICS[s][5](1) for s in range(159, 173)))
    check('Psionic Blast: HP set to 20% of max (17 mode 2) unless saved vs death (its hit SPL DSPS170H)',
          [(e['op'], e['p1'], e['p2'], e['save']) for e in subs['DSPS170H']] == [(17, 20, 2, 'poison')])
    _k, _l, heads = parse(spl(164, 1, 2, 'psi'))
    fx = [e for e in heads[0][2] if e['op'] in (318, 326)]
    check('Ego Whip: the defence chain (mark, hub on D 0, bridges D 1..40, the hit at the caster-stat chance)',
          [(e['op'], e['p2'], e['res']) for e in fx[:3]] == [(318, PSI_HIT, ''),
                                                            (326, SPLPROT_DEF_EQ, 'DSPDEF'), (326, SPLPROT_DEF_EQ, 'DSPDB01')]
          and len(fx) == 3 + PSI_DMAX and fx[-1]['res'] == 'DSPS164H'
          and struct.unpack_from('<BB', feature(psi_defence_fx(164)[-1], 1), 0x12) == (PSI_LAND, 100))
    _k, _l, heads = parse(spl(300, 1, 2, 'mons', 'ds2'))
    mfx = [e for e in heads[0][2] if e['op'] in (318, 326)]
    check('DS2 Psionic Blast (DSMN300): the same defence chain, its hit DSMN300H (Paralyzed, not on the outer SPL)',
          [(e['op'], e['p2'], e['res']) for e in mfx] == [(e['op'], e['p2'], e['res']) for e in fx[:-1]]
          + [(326, SPLPROT_ANY, 'DSMN300H')] and not any(e['op'] == 175 for e in heads[0][2]))
    check('defence: two rolls of 1..D both over R resist; D <= R always lands; R 0 counts as 19',
          psi_land(5, 5) == 100 and psi_land(10, 3) == 51 and psi_land(20, 10) == 75 and psi_land(20, 0) == psi_land(20, 19))
    check('defence bridges: target-9 326 on R 0..20 to the land chance - 1',
          all(e['tgt'] == TARGET_ORIGINAL and e['p2'] == SPLPROT_ROLL_EQ for e in subs['DSPDB12']) and
          [e['res'] for e in subs['DSPDB12']][:3] == ['DSPDL99', 'DSPDL15', 'DSPDL30'] and
          subs['DSPDL15'] == [dict(op=282, p1=15, p2=PSI_LAND - SCRIPTING_STATE1, timing=0, dur=ROUND, save=None)])
    check('Ego Whip: 1d4 rounds of sleep damage does not end, one band a face',
          [(e['op'], e['p2'], e['dur']) for e in PSIONICS[164][5](1)] == [(39, 1, k * ROUND) for k in range(1, 5)])
    _k, _l, heads = parse(spl(171, 1, 2, 'psi'))
    check('Synaptic Static: on the caster, SCRIPTINGSTATE5 marker',
          heads[0][3] == 5 and [(e['op'], e['p1'], e['p2']) for e in heads[0][2]] == [(282, 1, 4)])
    # DS2 monster powers (ds2-monster-attack-powers)
    kind, _l, heads = parse(spl(291, 1, 2, 'mons', 'ds2'))
    names = {pro_value(i) - 1: p[0] for i, p in enumerate(projectiles('ds2'))}
    check('Fire Drake breath: innate, 4d10 fire, save vs breath for half, a burst of 200 in DS2 projectl.ids',
          kind == INNATE and [(e['op'], e['n'], e['sides'], e['p2'], e['save'], e['half']) for e in heads[0][2]]
          == [(12, 4, 10, DMG['fire'], SAVE['breath'], 1)] and names[heads[0][4] - 2] == 'DSPB200')
    _k, _l, heads = parse(spl(293, 1, 2, 'mons', 'ds2'))
    check('Earth Tremor: on the caster, with its 720 burst', heads[0][3] == 5 and names[heads[0][4] - 2] == 'DSPB720')
    check('Psionic Blast power: psionic secondary type', spl(300, 1, 2, 'mons', 'ds2')[0x27] == PSI_SECTYPE)
    check('every mode-0 and on-hit power has a MONS row', set(MONS_OWN.values()) |
          {p for m in MONS_ON_HIT.values() for p in m.values()} <= set(MONS))
    _k, _l, heads = parse(spl(119, 1, 2))
    check('Neutralize Poison: cures poisoned (11) and removes the Poison spell DSSP120 (321, all timings)',
          [(e['op'], e['p2'], e['res']) for e in heads[0][2]] == [(11, 0, ''), (321, 0, 'DSSP120')])
    _k, _l, heads = parse(spl(136, 1, 2))
    check('Raise Dead: on a dead actor (3), casts the hub on non-elves only (326, splprot 16)',
          heads[0][3] == 3 and [(e['op'], e['p2'], e['res']) for e in heads[0][2]] == [(326, 16, RAISE_HUB)])
    bands = raise_bands()
    covered = [c for lo, hi, _ in bands for c in range(lo, hi + 1)]
    check('Raise Dead bands: CON 2-25 once each, CON 2 at 40%, 14 at 92%, 24-25 at 100%',
          covered == list(range(2, 26)) and bands[0] == (2, 3, 40) and (14, 14, 92) in bands
          and bands[-1] == (24, 25, 100))
    _k, _l, heads = parse(sub_spl(1, raise_spls()['DSRS10'], 5))
    check('Raise Dead CON 10: 0-74 raises (32) and takes 1 CON (10, timing 1), 75-99 bars DSSP136 (206)',
          [(e['op'], e['p1'], e['timing'], e['res'], e['prob']) for e in heads[0][2]]
          == [(32, 0, 1, '', (74, 0)), (10, -1, 1, '', (74, 0)), (206, 0, 1, 'DSSP136', (99, 75))])
    gates = raise_spls()
    check('Raise Dead gates: hub CON >= lo (157), gate CON < hi+1 (158)',
          [(e['p1'], e['p2']) for e in gates[RAISE_HUB]] == [(lo, 157) for lo, _, _ in bands]
          and all(gates[f'DSRG{lo:02d}'][0]['p1'] == hi + 1 and gates[f'DSRG{lo:02d}'][0]['p2'] == 158
                  for lo, hi, _ in bands))
    _k, _l, heads = parse(sub_spl(-1, FREE_RAISE_FX, 5))
    check('free raise (REST_RAISE): opcode 32 only, always (no roll, no CON loss)',
          [(e['op'], e['prob']) for e in heads[0][2]] == [(32, (100, 0))])
    exe = _ds1_exe()
    if exe:
        check('HIT_FX matches DSUN.EXE', all(hit_fx_from_exe(exe, sid) == HIT_FX[sid] for sid in HIT_FX))
        for sid in HIT_FX:
            rec = POWER_TABLE + 32 * (sid - 1)
            cast, snd, thrown = struct.unpack_from('<hBB', exe, rec + 13)
            flight = None if thrown == 255 else (
                f'D1FL{sid:03d}', struct.unpack_from('<H', exe, 0x41f40 + 3 * thrown)[0], exe[rec + 19])
            check(f'{sid} cast and flight match DSUN.EXE',
                  DS1_CAST.get(sid) == (None if cast == -1 else (cast, snd)) and DS1_FLIGHT.get(sid) == flight)
        check('ITEM_HIT_FX matches DSUN.EXE', all(hit_fx_from_exe(exe, sid) == v for sid, v in ITEM_HIT_FX.items()))
    scroll_ids = {1, 5, 6, 12, 20, 25, 27, 29, 32, 34, 39, 45, 48, 51, 53, 54, 64, 66, 67}   # RDFF 1400-1418
    check('every DS1 scroll spell has an SPL', scroll_ids <= set(SPELLS))
    pe = parse(spl(77, 1, 3))[2]
    check('Protection from Evil: opcode 219 vs alignment LE NE CE (IDS 8), 3 rounds a level, no save',
          len(pe) == MAX_LEVEL and all([(e['op'], e['p1'], e['p2'], e['dur'], e['save']) for e in h[2]] ==
                                       [(219, a, 8, 18 * lv, 0) for a in (0x13, 0x23, 0x33)]
                                       for lv, h in enumerate(pe, 1)))
    iu = parse(spl(75, 1, 3))[2]
    check('Invisibility to Undead: opcode 100 Protection:Creature GENERAL (3) UNDEAD (4) and its marker, 6 rounds',
          [(e['op'], e['p1'], e['p2'], e['dur']) for h in iu for e in h[2]] ==
          [(100, 4, 3, 36), (328, 0, WARD_STATE, 36)])
    sh = parse(spl(80, 1, 3))[2]
    check('Shillelagh: opcode 111 puts the club DI30024 in the hand for 4 rounds + 1 a level',
          len(sh) == MAX_LEVEL and all([(e['op'], e['res'], e['dur']) for e in h[2]] ==
                                       [(111, SHILLELAGH_ITM, 6 * (4 + lv))] for lv, h in enumerate(sh, 1)))
    cu = parse(spl(71, 1, 3))[2][0][2]
    check('DS1 Curse: -1 to hit only (opcode 54), no save penalty', [(e['op'], e['p1']) for e in cu] == [(54, -1)])
    hu = [e for e in parse(spl(32, 1, 3))[2][0][2] if e['op'] in (175, HOLD_UNDEAD_OP)]
    check('Hold Undead: opcode 185 (undead are immune to 175) matching GENERAL UNDEAD, save vs spells',
          [(e['op'], e['p1'], e['p2'], e['save']) for e in hu] == [(HOLD_UNDEAD_OP, 4, 3, 1)])
    hp = [e for e in parse(spl(87, 1, 3))[2][0][2] if e['op'] in (175, HOLD_UNDEAD_OP)]
    check('Hold Person: opcode 185 matching GENERAL HUMANOID (DS persons), save vs spells',
          [(e['op'], e['p1'], e['p2'], e['save']) for e in hp] == [(HOLD_UNDEAD_OP, 1, 3, 1)])
    _k, _l, heads = parse(spl(71, 1, 2))
    check('Curse: an enemies-only circle of 200 (DSPE200, PAF_ENEMY)',
          projectiles()[heads[0][4] - 2][:2] == ('DSPE200', 'E')
          and struct.unpack_from('<I', pro('E', 200), 0x200)[0] == PAF_ENEMIES)
    kind, level, heads = parse(spl(5, 1, 2))
    check('Color Spray: one fixed cone of 160 (DSPC160), hold 5 rounds',
          len(heads) == 1 and projectiles()[heads[0][4] - 2][:2] == ('DSPC160', 'C') and heads[0][1] == 15 and
          (heads[0][2][0]['op'], heads[0][2][0]['save']) == (175, 1))
    kind, level, heads = parse(spl(66, 1, 2))
    check('Monster Summoning III: one of three sub-spells (opcode 146, instant) by the shared roll, at the caster',
          [(e['op'], e['p2'], e['res'], e['prob'], e['resist']) for e in heads[0][2]] ==
          [(146, 1, 'D1M00053', (32, 0), 3), (146, 1, 'D1M00156', (65, 33), 3), (146, 1, 'D1M00160', (99, 66), 3)] and
          heads[0][3] == 5)
    kind, level, heads = parse(summon_spl(66, 160, 1))
    check('D1M00160: D1C00160 for 4+L rounds, whole roll (unsummon is not rerolled away), MR cannot keep it, at the caster',
          len(heads) == MAX_LEVEL and all(h[3] == 5 and [(e['op'], e['res'], e['prob'], e['resist']) for e in h[2]] ==
                                          [(67, 'D1C00160', (100, 0), NO_RESIST)] and h[2][0]['dur'] == (4 + h[0]) * ROUND
                                          for h in heads))
    check('Armor hit: sound 71 only', [e['op'] for e in parse(spl(1, 1, 2))[2][0][5]] == [174])
    check('Stoneskin 2 + L/2 skins', [h[2][0]['p1'] for h in parse(spl(53, 1, 2))[2]] == [2 + L // 2 for L in range(1, 10)])
    kind, level, heads = parse(spl(28, 1, 2))
    check('Fireball hit: area FX 8405, sound 95',
          [e['res'] for e in heads[0][5]] == ['D1E08405', 'D1S095'])
    check('Fireball wizard level 3', (kind, level) == (WIZARD, 3))
    check('Fireball Ld6 fire, save spells for half',
          all(len(h[2]) == 1 and (h[2][0]['op'], h[2][0]['n'], h[2][0]['sides'], h[2][0]['p2'], h[2][0]['save'],
                                  h[2][0]['half']) == (12, h[0], 6, DMG['fire'], 1, 1) for h in heads))
    names = [p[0] for p in projectiles()]
    check('Fireball flies to a point and bursts there',
          all(h[3] == 4 and h[4] == projectile_value(28, 1) for h in heads) and
          flight_pro(28)[0x200:] == pro('B', 80)[0x200:])
    check('DSPB080 radius 240 px (5 cells), no travel', struct.unpack_from('<HH', pro('B', 80), 0x08) == (3, 0) and
          struct.unpack_from('<H', pro('B', 80), 0x206)[0] == 240 and
          struct.unpack_from('<H', pro('C', 80), 0x206)[0] == 120 and
          struct.unpack_from('<I', pro('B', 80), 0x2c)[0] == 0 and
          struct.unpack_from('<I', pro('B', 80), 0x0c)[0] == 0)
    check('DS1 lines include the caster, cones and DS2 bursts spare it',
          struct.unpack_from('<I', pro('L', 40), 0x0c)[0] == 0 and
          struct.unpack_from('<I', pro('C', 40), 0x0c)[0] == PSF_IGNORE_CENTER and
          struct.unpack_from('<I', pro('B', 80, game='ds2'), 0x0c)[0] == PSF_IGNORE_CENTER)
    cone = [names[h[4] - 2] for h in parse(spl(59, 1, 2))[2]]
    check('Cone of Cold cone per level', cone == [pro_name('C', 40 * L) for L in range(1, 10)] and
          struct.unpack_from('<I', pro('C', 40), 0x200)[0] == PAF_CONE)
    lb = pro('L', 40)
    check('Lightning Bolt is a 480 x 120 px wall centred on the point, one pass (612E:2A99)',
          struct.unpack_from('<I', lb, 0x2c)[0] == (PEF_WALL | 16) and lb[0x21c:0x224] == b'D1BOLT\0\0' and
          struct.unpack_from('<I', lb, 0x200)[0] == 0x400 and struct.unpack_from('<HH', lb, 0x08) == (3, 0) and
          struct.unpack_from('<HH', lb, 0x204) == (480, 120) and lb[0x216] == 0 and
          struct.unpack_from('<H', lb, 0x210)[0] == WALL_DELAY)
    check('Magic Missile flies to one actor',
          all(h[3:5] == (1, projectile_value(9, 1)) for h in parse(spl(9, 1, 2))[2]))
    check('projectile names fit 8', all(len(n) <= 8 for n in names) and len(set(names)) == len(names))
    kind, level, heads = parse(spl(87, 1, 2))
    check('Hold Person priest 2, 2 rounds/level', (kind, level) == (PRIEST, 2) and
          heads[4][2][0]['op'] == HOLD_UNDEAD_OP and struct.unpack_from('<I', spl(87, 1, 2),
                                                             0x72 + 9 * 0x28 + (4 * 3 + 2) * 0x30 + 0x0e)[0] == 60)
    bad += selftest_ds2()
    dmg_rows = damage_2da().split('\n')[3:-1]
    check('damage.2da: 19 levels (Actor DAMAGE_LEVELS), no animations',
          len(dmg_rows) == 19 and all(r.split()[1:3] == ['*', '*'] for r in dmg_rows))
    cg_rows = [r.split() for r in cgtable_2da().split('\n')[3:-1]]
    check('cgtable.2da: 17 rows, no glow, sound -1 (no CHA_ lookup)',
          len(cg_rows) == 17 and all(r[1:] == ['*', '-1', '*'] for r in cg_rows))
    check('silent wav',silent_wav()[:4] == b'RIFF' and len(silent_wav()) == 44 + 2 * 1102)
    print('selftest:', 'FAIL ' + '; '.join(bad) if bad else f'ok ({len(SPELLS)} DS1, {len(DS2_SPELLS)} DS2 spells)')
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    strings = []
    print(write(sys.argv[1], lambda t: strings.append(t) or len(strings) - 1), 'spells')
