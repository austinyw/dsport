"""Write DSFLEE.baf and DSCOMBAT.baf, the generic creature AI, with DS's spell choice (creature-spell-weights).

DS (yuan-ti Battle.Ai.cs TrySpells, DSUN.EXE 6466:00B8): once a turn, each spell the creature has rolls
0 .. weight - 1 (SpellWeights, 37E5:0000; weight <= 0 or missing: never) and the highest roll is cast, if
AreaTarget (6466:0179) finds a cell for it: a touch spell only at a target within one cell. Ties keep the
earlier spell. The script does this natively, in one script pass (all actions instant, gemrb/override/scrinst.ids):
  R   once a round (LOCALS timer DSCASTRD, 6 s) for a creature with a set spell and an enemy in sight: zero the
      scratch rolls (GLOBAL DSRnnn: GlobalsGT reads GLOBAL only; the pass is single-threaded, so creatures
      cannot mix them up), clear DSPICK, set DSROLL, Continue.
  S   per spell it has (and, for touch spells, an enemy in reach): DSRnnn = 1d<weight>+1 (2 .. weight + 1, so
      0 stays "cannot"), Continue. SetGlobalRandom's dice form (third int, gen_ids.py): its plain form takes one
      random value per script pass, so all rolls of a pass would move together.
  P   the spell whose roll beats every earlier one and is not below any later one: DSPICK = nnn, Continue.
  Z   DSROLL = 0 and stop the pass (no Continue), so the cast block starts on the next pass as the running
      block (a block run through Continue does not become GemRB's lastResponseBlock, and the next pass would
      then interrupt its own cast).
  C   per spell: DSPICK = nnn -> StopMoving(), SpellRES at the nearest enemy, DSPICK = 0 (one cast a round),
      and GLOBAL DSCnnn += 1 (casts of nnn by all creatures, for scenarios: creature_spell_pick).
Then the plain attack. An area spell rolls only with no other creature of the caster's side within its reach of
the target (CONE_AIM, area_conds; creature-spell-area-score): presence, not DS's scoring (cells within 2 of the
target, the most enemy HP less friendly HP). See range_conds and step_blocks for range and movement.
DS2 gets its own script, gemrb/baf_ds2/DSCOMBAT.baf (the DS2 build compiles it over DS1's): DS2's weights and
set spells (SPIN ids differ, DSSP<DS2 id>), and DS2's pick floor (a roll of 0 is never cast; DS2_WEIGHTS).

Usage: dscombat.py            writes gemrb/baf/DSCOMBAT.baf and gemrb/baf_ds2/DSCOMBAT.baf
       dscombat.py --check    fails if either file is not what this writes
       dscombat.py --selftest simulates the pick blocks against DS's rule
"""
import math
import areaproj
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import creature_spells  # noqa: E402
import missilerange  # noqa: E402
import spells  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gemrb', 'baf', 'DSCOMBAT.baf')
OUT_DS2 = os.path.join(os.path.dirname(os.path.dirname(OUT)), 'baf_ds2', 'DSCOMBAT.baf')
OUT_FLEE = os.path.join(os.path.dirname(OUT), 'DSFLEE.baf')

# SpellWeights (yuan-ti CreatureRules.cs, DSUN.EXE 37E5:0000) for the set spells tools/spells.py writes.
# Cause Disease (98) has no entry: DS never casts it, so neither does the port.
WEIGHTS = {9: 40, 19: 25, 23: 27, 28: 63, 33: 47, 46: 59, 54: 35, 59: 55, 73: 10, 79: 19, 87: 15, 96: 10,
           98: 0, 109: 30, 115: 30, 120: 30, 132: 51, 137: 60}
# Tie order (DS: the creature's set order; here one fixed order, the old strongest-first list)
ORDER = [137, 132, 59, 120, 28, 33, 54, 46, 115, 87, 109, 23, 9, 19, 96, 98, 79, 73]

# DS2 (ds2-dscombat, 2026-12-06): DS2's DSUN.EXE keeps its weights in segtab entry 0x310 (segment 0x3C78, file
# 0x41980, 0xEB = 235 signed bytes, [SPIN id - 1]); its roll (file 0x5ef2e) is rand() * w / 0x8000 = 0 .. w - 1,
# and the pick loop (file 0x5eeb6) starts at best roll 0 and takes a roll only if it is above that, so a spell
# is cast only on a roll of 1 or more (a weight-0 spell never; a lone weight-10 spell 9 turns in 10). Below:
# every DS2 set spell's weight, zeros kept (the AI never casts those); --selftest checks them against the exe.
DS2_WEIGHTS_OFF = 0x41980
DS2_WEIGHTS = {3: 30, 8: 12, 9: 40, 13: 10, 25: 18, 28: 63, 29: 35, 33: 47, 34: 23, 37: 40, 40: 40, 43: 26,
               44: 59, 54: 35, 59: 55, 63: 20, 64: 30, 70: 0, 74: 0, 76: 0, 84: 0, 91: 0, 94: 0, 101: 0, 105: 0,
               106: 0, 115: 0, 116: 11, 119: 10, 120: 40, 122: 6, 131: 0, 141: 0, 143: 0, 151: 40, 152: 0,
               159: 30, 171: 0, 172: 30, 181: 0, 189: 0, 195: 20, 199: 51, 209: 0, 211: 0, 212: 0, 223: 0,
               229: 0, 230: 0, 231: 0}
# Port decision: no heal is cast at the nearest enemy (DSCOMBAT's only target): the cures and Heal go to hurt
# allies through DS2_HEALS below instead of the weighted pick (Cure Critical Wounds weighs 20 in the exe).
DS2_NOT_AT_ENEMY = {171, 195, 211}
# Port decisions (user, 2026-12-07, ds2-ai-heal-ally (b): "the ai should heal you when its a good idea"). DS2's AI
# never heals: every cast aims at the foes' cell (picker file 0x5ef81), and 171/211 weigh 0. Here a caster heals
# when it is the better move than attacking:
# - who: itself or one of its 5 nearest allies it sees (its own side by EA: [EVILCUTOFF] for a hostile caster,
#   [GOODCUTOFF] for an allied one; IDS targeting skips the caster, so Myself is tried on its own), most hurt
#   first: everyone below 25 % HP before anyone below 50 %.
# - when: below half HP. An ally that falls loses all its later attacks, which outweighs one round of the
#   caster's own (DS2 casts one spell a round either way); above half, the attack is the better move.
# - which: the biggest heal that is not wasted: the ally has lost at least the spell's average heal
#   (Heal 211 restores everything, so a loss of 30; Cure Critical Wounds 195 3d8+3 = 16; Cure Serious Wounds
#   171 2d8+1 = 10). A smaller loss gets no heal: the round goes to the attack.
DS2_HEALS = ((211, 30), (195, 16), (171, 10))           # (SPIN id, HP lost at least), biggest first
HEAL_TIERS = (25, 50)                                   # HPPercentLT tiers, most hurt first
HEAL_ALLIES = 5                                         # Myself, then the 1st..5th nearest of the caster's side
# Steal Breath (143, Silence for 3 rounds at an enemy) weighs 0 in the exe; the port gives it 30, like the
# set's Bestow Curse and Cause Serious Wounds, so set 8 casters use it (port decision, ds2-ai-heal-ally (b)).
# DS2_WEIGHTS stays the exe's table (--selftest); weights('ds2') applies this over it.
DS2_PORT_WEIGHTS = {143: 30}
# Tie order: the sets' order (sets 1..12, each spell where it first appears)
DS2_ORDER = [9, 33, 28, 44, 59, 64, 70, 74, 84, 91, 94, 106, 105, 115, 34, 54, 76, 101, 8, 13, 25, 29, 37, 43,
             63, 3, 40, 116, 122, 141, 151, 171, 172, 195, 199, 209, 211, 229, 230, 231, 120, 189, 212, 223, 119,
             131, 143, 159, 152, 181]
# Lowest roll that can be picked: DS1 any (yuan-ti Battle.Ai.cs), DS2 1 (above). The script's DSRnnn is roll + 2.
MIN_ROLL = {'ds1': 0, 'ds2': 1}
# "In reach" for a touch spell: DS one cell (48 port px). Range(o,n) is true within n + 1 search-map cells
# (16 x 12 px, squared distance), so a diagonal neighbour cell (3, 4) needs n = 4.
TOUCH_RANGE = areaproj.SHARED.range_units(broad=True)


def touch_checks(enemy, iso_areas):
    near = f'Range({enemy},{TOUCH_RANGE})'
    if not iso_areas:
        return [near]
    # The shared script follows the caster across areas. Only the extra
    # search square along an iso diamond's wide diagonal needs AreaCheck.
    return [f'Range({enemy},{areaproj.ISO.range_units(broad=True)})',
            f'OR({1 + len(iso_areas)})', near, *(f'AreaCheck("{a}")' for a in iso_areas)]


# Area aim (creature-spell-area-score; user decision 2026-12-06: presence, not DS's HP score): an area spell rolls
# only if no other creature of the caster's side stands within its reach of the target (the nearest enemy T).
# NextTriggerObject(T) runs the next trigger with T as its Sender (GemRB #2616, on ship-install), so there
# NearestEnemyOf(Myself) is the caster's side nearest T (the caster included: XthNearestEnemyOf skips only T).
# DS1 bursts and lines include the caster. For other shapes and games, when the caster is
# within reach of T the second nearest is tested, else the nearest. Reach (port px around T): a burst's
# radius, half a line's or wall's diagonal; a cone spreads from the caster and BAF cannot test its wedge, so the
# port tests a circle of CONE_AIM px around T (5 DS cells, Fireball's radius; a per-level reach would grow to
# 540 px at level 9). Neither 'A' nor 'O' buffs aim at enemies (see haste_block). Range(o,n) is true within n + 1
# search-map units, the same 16:12 px ellipse GemRB's explosion uses, so n = ceil(px / 16) leaves one unit for
# the creatures' own size. Fallback target (creature-spell-area-fallback-target; DS AreaTarget 6466:0179 looks for
# another cell): when the nearest enemy fails the check, the same check runs on the second nearest enemy (its own
# range gate and Detect), and the spell rolls with LOCALS DSA<id> = 2, so its cast goes to SecondNearestEnemyOf;
# the nearest enemy's blocks come after and reset DSA<id> to 0, so the nearest wins when both pass. Not ported:
# DS's HP sums and its search of the cells within 2 of a target. DS1's step back before a cast is difficulty
# tactic 3 (step_blocks).
AIM2 = 'SecondNearestEnemyOf(Myself)'
CONE_AIM = areaproj.SHARED.length(5 * areaproj.CELL)
SEARCH_UNIT = 16
# A creature's IE_VISUALRANGE (Range units; CREImporter sets VOODOO_VISUAL_RANGE, 28 outside PST): a spell range
# this long never needs a range gate.
VISUAL_RANGE = 28


# An any-side buff ('O', DS2 Haste 30; ds2-haste-any-side) hastes whoever stands in its area, foes too. The AI
# keeps it out of the offensive pick. See haste_block for DS2's separate friendly aim.
def any_side_buff(sid, game='ds1'):
    area = spells.GAMES[game][1]
    return sid in area and area[sid][0] == 'O'


def area_reach(sid, game='ds1'):
    """Range n of area spell sid's reach around its target, or None for a non-area spell (see CONE_AIM)."""
    area = spells.GAMES[game][1]
    if sid not in area or area[sid][0] in 'AO':
        return None
    shape = area[sid][0]
    size = max(spells.area_size(sid, lv, game) for lv in range(1, spells.MAX_LEVEL + 1))
    if shape == 'C':
        px = CONE_AIM
    elif shape == 'B':
        px = spells.explosion_radius(shape, size)
    else:                               # a box: L long along the facing, W across it, its thickness along
        width = spells.explosion_radius(shape, size)
        other = (width * spells.LINE_LENGTH if shape == 'L'
                 else spells.DS2_WALL_THICKNESS[sid] * spells.PX_PER_SIXTEENTH)
        px = math.hypot(width, other) / 2
    return math.ceil(px / SEARCH_UNIT)


def range_conds(sid, game='ds1', enemy='NearestEnemyOf(Myself)'):
    """[trigger lists], one roll block each, for spell sid's range (creature-spell-range-stepback; DS TrySpells
    rolls only a spell its target is in range of). The SPL range (spells.ie_range, 16 px units like Range) grows
    with the caster level for some spells; a class-0 creature casts at its XP level (GetXPLevel, which LevelGT
    reads too) and levels past MAX_LEVEL use the last header. Levels with the same gate share one block; a range
    of VISUAL_RANGE or more needs no gate (GemRB caps a casting distance at the visual range, and SEE_ENEMY tests
    sight). Touch spells keep TOUCH_RANGE (one DS cell, below their SPL range)."""
    if touch(sid, game):
        return [[]]
    top = spells.MAX_LEVEL
    gates = [r if r < VISUAL_RANGE else None for r in (spells.ie_range(sid, lv, game) for lv in range(1, top + 1))]
    out, lo = [], 1
    for lv in range(1, top + 1):
        if lv < top and gates[lv] == gates[lv - 1]:
            continue
        conds = ([f'LevelGT(Myself,{lo - 1})'] if lo > 1 else []) + ([f'LevelLT(Myself,{lv + 1})'] if lv < top else [])
        out.append(conds + ([f'Range({enemy},{gates[lv - 1]})'] if gates[lv - 1] else []))
        lo = lv + 1
    return out


def hits_caster(sid, game):
    return game == 'ds1' and spells.GAMES[game][1].get(sid, (None,))[0] in ('B', 'L')


def area_conds(sid, game='ds1', target='NearestEnemyOf(Myself)'):
    """[trigger lists], one roll block each, for area spell sid's aim check at `target` (none: [[]]). After
    NextTriggerObject(target) the target is the Sender, so its Nearest/SecondNearestEnemyOf(Myself) is the
    caster's side nearest it."""
    n = area_reach(sid, game)
    if n is None:
        return [[]]
    enemy, nto = 'NearestEnemyOf(Myself)', f'NextTriggerObject({target})'
    outside = [f'!Range({target},{n})', nto, f'!Range({enemy},{n})']
    if hits_caster(sid, game):
        return [outside]
    return [[f'Range({target},{n})', nto, f'!Range(SecondNearestEnemyOf(Myself),{n})'], outside]
TIMER, ROUND = 'DSCASTRD', 6
# DS1 psionic powers in the monster sets (creature_spells.PSI_SETS): PSP cost (power record byte +1, DSUN.EXE
# 3FB9:0000; --selftest checks pregens.psi_costs), self powers (target 7) and touch powers (range -2, a reach).
PSI_COST = {139: 18, 140: 40, 141: 10, 142: 5, 143: 8, 144: 7, 147: 11, 161: 7, 162: 5, 163: 6, 164: 4,
            165: 5, 166: 4, 170: 10, 146: 10, 148: 12, 167: 3, 169: 0, 172: 1}
ENHANCED_STRENGTH, DOMINATION = 154, (159, 160)
IE_STR = 36                                        # stats.ids STR (not on the compiler's ids path)
# Absorb Disease is beneficial. A monster uses it on itself.
PSI_SELF = spells.PSI_SELF | {148}
PSI_TOUCH = {147}
# power check (psionics.md "Using a power", step 2): (ability 0..5 Str Dex Con Int Wis Cha, signed modifier) from
# the power record's byte +0 (pregens.psi_costs; --selftest checks it); a monster's rank is 1, so the score is
# ability + modifier. ABILITY_STATS: stats.ids STR DEX CON INT WIS CHR (not on the compiler's ids path).
PSI_CHECK = {139: (2, -3), 140: (4, -4), 141: (2, -2), 142: (2, -2), 143: (2, -2), 144: (2, -3), 147: (2, -3),
             154: (4, -3), 159: (4, -4), 160: (4, -6), 161: (4, -4), 162: (3, -5), 163: (4, -2), 164: (4, -3),
             165: (4, -4), 166: (4, -3), 170: (4, -5),
             146: (2, -2), 148: (2, -3), 167: (4, -2), 169: (4, -7), 172: (4, -3)}
ABILITY_STATS = (36, 40, 41, 38, 39, 42)
PSI_FORCE = 'DSPSFORCE'     # GLOBAL, set by DSHarness from a scenario's psi_check: 1 every check passes, 2 fails

# DS2 monster-faction infighting (tasks ds2-faction-infighting, ds2-faction-matrix-gaps;
# .okf/gameplay/allegiance-hostility.md). Exact symmetric hostility matrix from DS2 DSUN.EXE 0x23821-0x23992:
#   - 0x23821: A.allegiance == B.allegiance -> never hostile (so 8 never fights 8).
#   - Symmetric over three bitmask pairs:
#       {0,4,5,6} vs {7,8,9,10,11}  (0x0071 vs 0x0f80) — covered by IE ALLY <-> ENEMY (NearestEnemyOf)
#       {2,7,8}   vs {3,4,6,10,11}  (0x0184 vs 0x0c58) — 0x0c58 has NO bit 8 or 9
#       {3,9,10}  vs {2,5,6,8,11}   (0x0608 vs 0x0964)
# Every fighting DS2 allegiance (2..11) carries its value in CRE SPECIFIC (translate.core.DS2_FACTIONS; DS1
# creatures all carry 0 so these blocks never fire in DS1). Below are every hostile pair not already covered by
# IE's ALLY <-> ENEMY, verified 12x12 against DSUN.EXE in --selftest. No DS2 creature with allegiance 2 or 3 has
# a spell set, so neutral faction casters do not occur.
DS2_MATRIX_OFF = 0x2383b
FACTION_FOES = {
    2: (3, 4, 6, 9, 10, 11),
    3: (2, 5, 6, 7, 8, 11),
    4: (2,),
    5: (3,),
    6: (2, 3),
    7: (3, 10, 11),
    8: (3, 9, 10, 11),
    9: (2, 8, 11),
    10: (2, 7, 8, 11),
    11: (2, 3, 7, 8, 9, 10),
}


# DS2: no fight without the party (task ds2-yuanti-infighting). DS runs the AI only in combat mode, which only a
# script (GPL FIGHT, an attack trigger) or the party's attack starts, and even then a monster with no visible
# party-side target skips its round (ref/opends combat-flow.md section 3, the placement target scan). So DS2's
# placed mixed groups (D2RG37: Yuan-ti 432..434 = allegiance 5 among 467 = 7, interleaved) stand side by side
# until the party arrives. GemRB runs DSCOMBAT all the time, so every attack and cast at a non-party foe also
# needs the party in a fight (CombatCounter: a PC attacked or was attacked in the last 150 ticks) or a PC in
# sight. Before the faction See, so LastSeenBy stays the faction foe.
# NO_INIT: nor while the area's init, which may still make this creature neutral, runs (bafbuild.init_hold;
# ds2-jerrid-attacks-on-arrival). In the gate, not a block of its own: that would clear orders the init queued.
NO_INIT = '!GlobalTimerNotExpired("DSINIT","GLOBAL")'
PARTY_GATE = [NO_INIT, 'OR(2)', '  CombatCounterGT(0)', '  See([PC])']


def faction_blocks(gate=()):
    out = []
    for a, foes in FACTION_FOES.items():
        for f in foes:
            out.append(block([f'Specifics(Myself,{a})', *gate, f'See([0.0.0.0.{f}])'],
                             ['Attack(LastSeenBy(Myself))']))
    return out

HEAD = '''// Generic combat AI for every converted creature (CRE default script slot 0x268; actors.py).
// GENERATED by tools/dscombat.py: edit that, then run it (dscombat.py --check fails on a stale file).
// Dark Sun decides who fights by allegiance (combat record +0x1D -> EA in the CRE): hostile creatures
// (ENEMY) attack the party and its allies, allied ones (ALLY) attack enemies; neutral ones have no
// NearestEnemyOf and do nothing. DS starts combat with FIGHT (and the party's attacks); here, as in BG,
// a creature attacks the nearest enemy it sees (port decision: lean to BG rules). FIGHT maps to nothing.
// Last, DS2's monster factions (CRE SPECIFIC = DS2 allegiance 2, 3, 8..11) attack the foes DS2's hostility
// matrix gives them (tools/dscombat.py FACTION_FOES).
//
// Casters first: once a round a creature with memorised DS spells (DSSP<SPIN id>.SPL; actors.py,
// .okf/gameplay/creature-spell-sets.md) picks one as DS does: each spell it has rolls 1d<weight>
// (SpellWeights), touch spells only with an enemy in reach, area spells only with none of the caster's side near
// the target (NextTriggerObject, GemRB #2616; failing that, at the second nearest enemy), the highest roll is cast (tools/dscombat.py has the details). HaveSpellRES works directly with GemRB #2602 (on ship-install). The cast is the plain BG
// SpellRES (walks into range, can be disrupted, spends the memorised copy); StopMoving() first, since
// ClearActions keeps the walk path and SpellRES waits while InMove() (spellres-bout-stuck).
// DS1 psionics: a monster with a psionic set and no set spell left draws one of the set's 10 powers a round and
// uses it if its LOCALS pool DSPSP pays (tools/dscombat.py psi_blocks; pool set by its DSPI<set><psp> script).
// A creature with a missile weapon shoots while its nearest enemy is far and fights in melee up close
// (tools/dscombat.py missile_blocks).
// Casters step back before non-touch spells within five cells on every difficulty.
// Hard and Hideous add tactics in Difficulty-gated blocks (focus the wounded; on Hideous
// also go for casters, retreat once when badly hurt, aim area spells at clusters, cast the heaviest spell):
// tools/dscombat.py "Difficulty tactics", and more (interrupt a casting enemy, call for help, keep an archer's
// range, skip a spell the target already suffers; on Hideous also use a heal item, finish the helpless, guard a
// casting ally, spread out on the party): tools/dscombat.py "More tactics". Easy and Balanced run none of them.
'''
HEAD_DS2 = '''//
// DS2 (gemrb/baf_ds2, compiled over DS1's DSCOMBAT by the DS2 build): DS2 SPIN ids and DS2's SpellWeights
// (DSUN.EXE file 0x41980); a roll of 0 is never cast (DS2's pick starts at best roll 0), so the pick blocks
// need DSRnnn above 2. Heals are not in the pick: the first blocks heal a hurt ally or the caster when that beats
// attacking (port decision, tools/dscombat.py DS2_HEALS); Steal Breath has a port weight (DS2_PORT_WEIGHTS).
// No fight without the party: the pick, the attack and the faction blocks also need the party in a fight
// (CombatCounterGT) or a PC in sight, as DS runs its AI only in combat (tools/dscombat.py PARTY_GATE). A foe that has
// seen a PC goes after the party without that (pursue_blocks). None of it while the area's init runs (DSINIT).
'''

# GemRB's See() resolves its object with GA_NO_HIDDEN, and the Myself filter applies that flag to the creature
# itself with no checker (Objects.cpp Myself, Actor::ValidTarget), so a creature made invisible loses its own
# Myself: See(NearestEnemyOf(Myself)) stays false and its AI stops (creature-psionic-invisible-stall; Exists(),
# Range() and See([PC]) still work). Detect() is the same test without that flag; NearestEnemyOf already skips
# enemies the creature cannot see (DoObjectChecks: invisible, sanctuary), so a visible creature acts as before.
SEE_ENEMY = 'Detect(NearestEnemyOf(Myself))'

# Difficulty tactics (task difficulty-tactical-ai-build; the user's picks of 2026-12-11 in difficulty-tactical-ai).
# Except for tactic 3, each tactic starts with a Difficulty trigger (Hard = slider 3 =
# Difficulty(4), Hideous = slider 4 = Difficulty(5)). New behaviour, by level:
#   1 focus the wounded (Hard, Hideous): attack and cast single-target spells at the nearest of the 5 nearest
#     enemies in sight below WOUNDED_PCT % HP, not just the nearest.
#   2 go for casters (Hideous): failing that, at the nearest of the 5 nearest enemies within CASTER_REACH that has
#     a preserver, cleric, druid or psionicist level (LevelInClassGT, multi-classes included; class ids as in
#     skill-checks.md), so a monster does not cross the map past fighters.
#   3 casters keep their distance (all difficulties): with a non-touch spell picked and an enemy within
#     STEP_RANGE, run from it for STEP_TIME s, then cast (creature-step-back-all-difficulties).
#   4 retreat when badly hurt (Hideous): below RETREAT_PCT % HP with one of its side within RETREAT_ALLIES, run
#     from the nearest enemy for RETREAT_TIME s, once per creature (LOCALS DSFLED), then fight on.
#   5 aim area spells (Hideous): cast at the nearest of the 5 nearest enemies with two, else one, of its own side
#     within the spell's reach, none of the caster's side (the caster included) in it. The roll's aim check
#     (area_conds) stays at the nearest enemy; with no such cluster the cast goes to the nearest as before.
#   6 best spell (Hideous): every castable spell scores its weight, not 1d<weight>, so the heaviest is cast (ties:
#     the order, as before).
# Touch spells and DS1 psionics keep the nearest enemy (their reach and cost checks test it). Tactics 1 and 2 are
# attack and cast blocks of their own, tried before the plain ones (picked_targets). GLOBAL counters for
# scenarios, one per block start: DSTWND / DSTCST (attacks or casts at a wounded / caster target), DSTATK (those
# not at the nearest enemy), DSTSTP (steps back), DSTFLE (retreats), DSTAIM (area casts at a cluster).
HARD_UP, HIDEOUS = 'DifficultyGT(3)', 'Difficulty(5)'
WOUNDED_PCT = 35
CASTER_CLASSES = (1, 3, 11, 22)             # Preserver (MAGE), Cleric, Druid, Psionicist
CASTER_REACH = 24                           # Range units (16 px): about 8 DS cells
STEP_RANGE, STEP_TIME = 15, 2               # DS1 StepBackRange = 5 cells (240 px); seconds
ARCHER_RANGE = 6                            # about 2 DS cells
RETREAT_PCT, RETREAT_TIME, RETREAT_ALLIES = 25, 4, 20
NEAREST = 'NearestEnemyOf(Myself)'
AWAY_TICKS = 15                             # step_away's RunAwayFrom: one second
NTH = ('Nearest', 'SecondNearest', 'ThirdNearest', 'FourthNearest', 'FifthNearest')
SIDES = (('Allegiance(Myself,EVILCUTOFF)', '[EVILCUTOFF]', '[GOODCUTOFF]'),
         ('Allegiance(Myself,GOODCUTOFF)', '[GOODCUTOFF]', '[EVILCUTOFF]'))   # (test, own side, enemies' side)


# More tactics (task difficulty-smarter-enemies-more-build; the user's picks of 2026-12-12 in
# difficulty-smarter-enemies-more), each its own Difficulty-gated block as above (GemRB 0.9.5 behaviour of each
# trigger in .okf/engine/gemrb-facts.md "Enemy tactics"):
#   7 interrupt casters (Hard, Hideous): an enemy within INTERRUPT_REACH that is casting (stance IE_ANI_CAST,
#     AnimState; GemRB's SpellCast trigger only fires once the cast is done) is the target of attacks and
#     single-target spells before any other (a hit can spoil the cast).
#   8 call for help (Hard, Hideous): the first time a creature sees an enemy it shouts (Shout(SHOUT_ID), GemRB's
#     fixed hearing radius); one of its side that hears it and sees no enemy walks to the shouter.
#   9 heal item (Hideous): below POTION_PCT % HP, a creature carrying one of HEAL_ITEMS uses it on itself, once.
#     The flag and the counter come after the use: UseItem waits while the creature's last cast or item use still
#     fills its round (AuraPolluted), and a block that interrupts the wait must not cost it the item.
#   10 finish the helpless (Hideous): an enemy asleep, stunned, helpless or held (StateCheck HELPLESS_STATES, stat
#     IE_HELD) is the target before tactic 1's wounded.
#   11 archers keep range (Hard, Hideous): with a ranged weapon equipped (IsWeaponRanged) and an enemy within
#     ARCHER_RANGE, run from it for STEP_TIME s, then shoot; again at most every ARCHER_WAIT s.
#   12 guard the caster (Hideous): one of its side within GUARD_REACH is casting (monsters have no class levels,
#     so the cast stance marks a caster) and an enemy is within GUARD_CLOSE of it: attack that enemy.
#   13 skip wasted spells (Hard, Hideous): a disabling spell (WASTED) does not roll, or is not cast at a picked
#     target, when the target already suffers it. Every castable spell goes at an enemy (castable drops buffs), so
#     there is no self buff to skip.
#   14 spread out (Hideous): when its nearest enemy, out of its reach, already has two of its side within
#     SPREAD_REACH, attack the second nearest enemy instead.
# GLOBAL counters: DSTINT, DSTSHT (shouts), DSTHRD (answers), DSTPOT, DSTHLP, DSTARC, DSTGRD, DSTWST, DSTSPR.
INTERRUPT_REACH = 12                        # about 4 DS cells
CAST_STANCE = 2                             # IE_ANI_CAST (CharAnimations.h): the stance during the casting time
SHOUT_ID = 77                               # Heard() id of tactic 8 (no other script shouts)
POTION_PCT = 35
# items.heal_item's fruit and potions, strongest first (--selftest compares them with the item records):
# Full heal fruit first, then DS1 Pears (Serious, Light) or DS2 Heal and Critical, Serious, Light cures.
HEAL_ITEMS = {'ds1': ('DI31028', 'DI31021', 'DI31030'),
              'ds2': ('DI31990', 'DI31930', 'DI31925', 'DI31980', 'DI31921', 'DI31970', 'DI31900', 'DI31941')}
# Hideous fruit (task difficulty-hideous-enemy-fruit): on Hideous every enemy person (CRE GENERAL HUMANOID, which
# actors.cre_general gives people: humans, elves, dwarves, muls, half-giants, ...; animals, monsters and undead carry
# no food) that carries no heal item of its own is given one Cure Light fruit, once (LOCALS DSFRUIT), so tactic 9 has
# something to eat. SetItemFlags marks it undroppable (CRE item flag 8): a creature killed before it eats keeps it
# (Actor::Die drops only droppable items), so Hideous gives no extra healing loot; HasItem and UseItem still find
# it. A creature that has its own heal item gets nothing (CreateItem could stack onto it and the flag would then keep
# its loot too). Other levels never run the block, so their inventories stay as built. GLOBAL counter DSTFRT (gifts).
FRUIT = {'ds1': 'DI31030', 'ds2': 'DI31941'}   # DS1 Pear (Cure Light Wounds); DS2 Cure Light fruit
UNDROPPABLE = 8                             # IE_INV_ITEM_UNDROPPABLE (Inventory.h)
HELPLESS_STATES = 0x29                     # STATE_SLEEP | STATE_STUNNED | STATE_HELPLESS (ie_stats.h)
IE_HELD = 58                                # stats: set by Hold (opcodes 175, 185), not a state bit
ARCHER_WAIT = 6
GUARD_REACH, GUARD_CLOSE = 15, 8
SPREAD_REACH = 5                            # Range units: next to the enemy
HELD = 'CheckStatGT({},0,%d)' % IE_HELD
WASTED = {'ds1': {87: HELD, 79: 'StateCheck({},4)', 96: 'StateCheck({},262144)'},   # STATE_PANIC, STATE_BLIND
          'ds2': {64: HELD}}


def nth_enemy(n):
    return f'{NTH[n - 1]}EnemyOf(Myself)'


def nth_own(n, own):
    return own if n == 1 else f'{NTH[n - 1]}({own})'


def picked_targets():
    """Tactics 7, 10, 1 and 2, in priority order: [(triggers, the enemy, [counter actions])]. Each use is its own
    non-Continue block (attack_blocks, the cast loop), never a target variable set by an always-matching Continue
    block: GemRB's pass returns at the first matching block when it is the last-run one and the creature is busy
    (GameScript::Update), so such a head block would stall the whole script while the creature attacks or casts."""
    out = []
    for n in range(1, len(NTH) + 1):
        e = nth_enemy(n)
        far = ['IncrementGlobal("DSTATK","GLOBAL",1)'] if n > 1 else []
        out.append(([HARD_UP, f'Detect({e})', f'Range({e},{INTERRUPT_REACH})', f'AnimState({e},{CAST_STANCE})'], e,
                    ['IncrementGlobal("DSTINT","GLOBAL",1)'] + far))
    for n in range(1, len(NTH) + 1):
        e = nth_enemy(n)
        far = ['IncrementGlobal("DSTATK","GLOBAL",1)'] if n > 1 else []
        for state in (f'StateCheck({e},{HELPLESS_STATES})', HELD.format(e)):
            out.append(([HIDEOUS, f'Detect({e})', f'HPGT({e},0)', state], e,
                        ['IncrementGlobal("DSTHLP","GLOBAL",1)'] + far))
    for n in range(1, len(NTH) + 1):
        e = nth_enemy(n)
        far = ['IncrementGlobal("DSTATK","GLOBAL",1)'] if n > 1 else []
        out.append(([HARD_UP, f'Detect({e})', f'HPGT({e},0)', f'HPPercentLT({e},{WOUNDED_PCT})'], e,
                    ['IncrementGlobal("DSTWND","GLOBAL",1)'] + far))
    for n in range(1, len(NTH) + 1):
        e = nth_enemy(n)
        far = ['IncrementGlobal("DSTATK","GLOBAL",1)'] if n > 1 else []
        out.append(([HIDEOUS, f'Detect({e})', f'Range({e},{CASTER_REACH})', f'OR({len(CASTER_CLASSES)})'] +
                    [f'  LevelInClassGT({e},0,{c})' for c in CASTER_CLASSES], e,
                    ['IncrementGlobal("DSTCST","GLOBAL",1)'] + far))
    return out


# Pursuit (ds1-arena-combat-stalls): GemRB's NearestEnemyOf only finds enemies within the creature's sight
# (about 400 px), so once its target died a hostile creature with every other PC further away stood still for
# good (the arena: the announcer's HUNT is Attack(Player1); with Player1 dead the horde idled). DS keeps every
# combatant fighting each round until one side is gone. A hostile creature that has seen a PC (DSFOUGHT, set
# once) and sees no enemy now walks at the first living PC in its area and attacks it; the plain attack block
# takes over once one is in sight. DS2 too (ds2-dscombat-pursuit: an umber hulk stood by its dead target with three PCs
# 900 px away). There DSFOUGHT needs a PC in sight, not just any enemy, so a foe that only met an allied NPC or a
# faction foe never crosses the map for the party (ds2-yuanti-infighting). The pursuit itself is not behind PARTY_GATE:
# its combat counter runs only 150 ticks past the last blow at or by a PC, so a foe that killed an allied NPC after
# its PC target stood still again (ds2-pursuit-gate-lapses). Only ENEMY pursues, and only PCs, never a faction foe.
#
# It names the PC, so it must ask itself what NearestEnemyOf asks: can the creature perceive that PC (task
# undead-pursue-warded-party)? A PC it cannot perceive is passed over for the next one. Wards: spells.py marks
# Invisibility to Undead's opcode 100 with a spell state, as no trigger reads that opcode. Invisibility and
# Sanctuary: the core drops an Attack at such a PC at once (AttackCore, IsInvisibleTo), so the creature stood still
# although another PC was visible. A creature that sees invisible sees through both of these, not through the ward.
# The core never drops an Attack that already runs at a PC who is warded only then: ward_block does.
FOUGHT = 'DSFOUGHT'
IE_SEEINVISIBLE, STATE_INVISIBLE, SS_SANCTUARY = 81, 16, 20       # ie_stats.h, opcode_params.h


def warded(who):
    return f'CheckSpellState({who},{spells.WARD_STATE})'


def ward_block():
    """An undead whose current target (LastTargetedBy: 0 again after ClearActions) is warded lets go of it."""
    return block([f'General(Myself,{spells.GEN_UNDEAD})', warded('LastTargetedBy(Myself)')],
                 ['IncrementGlobal("DSWARDED","GLOBAL",1)', 'ClearActions(Myself)'])


def perceives(who):
    sees = f'  CheckStatGT(Myself,0,{IE_SEEINVISIBLE})'
    return ['OR(2)', f'  !General(Myself,{spells.GEN_UNDEAD})', f'  !{warded(who)}',
            'OR(2)', sees, f'  !StateCheck({who},{STATE_INVISIBLE})',
            'OR(2)', sees, f'  !CheckSpellState({who},{SS_SANCTUARY})']


def fought_block(game='ds1'):
    return block(([NO_INIT, 'See([PC])'] if game == 'ds2' else [SEE_ENEMY]) + ['Allegiance(Myself,ENEMY)', f'Global("{FOUGHT}","LOCALS",0)'],
                 [f'SetGlobal("{FOUGHT}","LOCALS",1)', 'Continue()'])


def pursue_blocks():
    """A PC on its feet first (2048 STATE_DEAD, 32 STATE_HELPLESS: knocked out, DSDeathBand.py), then a knocked-out one."""
    return [block([f'Global("{FOUGHT}","LOCALS",1)', 'Allegiance(Myself,ENEMY)', f'!{SEE_ENEMY}',
                   f'InMyArea(Player{n})', f'!StateCheck(Player{n},2048)'] + ([f'!StateCheck(Player{n},32)'] if up else [])
                  + perceives(f'Player{n}'),
                  ['IncrementGlobal("DSPURSUE","GLOBAL",1)', f'Attack(Player{n})'])
            for up in (True, False) for n in range(1, 7)]


def step_away():
    """Walk straight away from the nearest enemy, to three times the distance: P + 2 * (P - E).

    Not RunAwayFrom alone: since GemRB 0.9.6 Map::RunAway leaves the runner's own footprint in the search map, so its
    first steps count as blocked and it mostly stays where it is (archer-steps-back-0-9-6). Points are packed
    y << 16 | x (SaveObjectLocation) and subtract as one number; the split halves go into the creature's
    SAVEDXPOS / SAVEDYPOS (stats 236, 237), where ReturnToSavedLocation walks. With no way there (a wall behind)
    that ends at once and RunAwayFrom has its try. The script runs the block again when both are done."""
    return retreat_point('Myself', NEAREST) + ['ReturnToSavedLocation(Myself)', f'RunAwayFrom({NEAREST},{AWAY_TICKS})']


def retreat_point(who, threat, shift=0):
    """Save P + 2 * 2**shift * (P - E) on the runner. Do the arithmetic on the caller
    so a named runner needs just one ActionOverride, which clears earlier orders."""
    x, e = '"DSBKX","LOCALS"', '"DSBKY","LOCALS"'
    scale = [f'GlobalShL({e},{shift})'] if shift else []
    return [f'SaveObjectLocation("LOCALSDSBKX","",{who})', f'SaveObjectLocation("LOCALSDSBKY","",{threat})',
            f'GlobalSubGlobal({e},{x})', *scale, f'GlobalSubGlobal({x},{e})', f'GlobalSubGlobal({x},{e})',
            f'SetGlobal({e},0)', f'GlobalBOrGlobal({e},{x})', f'BitGlobal({x},65535,1)', f'GlobalShR({e},16)',
            f'ChangeStatGlobal({who},"LOCALSDSBKX",236,0)', f'ChangeStatGlobal({who},"LOCALSDSBKY",237,0)']


def flee_baf():
    """DS1 mind 1 (DSUN.EXE 612E:0BAD) keeps retreating while the threat is in sight."""
    actions = retreat_point('Myself', NEAREST) + ['ReturnToSavedLocation(Myself)']
    return ('// Generated by tools/dscombat.py for DS mind 1 (civilians).\n'
            f'IF\n  See({NEAREST})\nTHEN\n  RESPONSE #100\n    ' + '\n    '.join(actions) + '\nEND\n')


def retreat_blocks():
    """Tactic 4: once, below RETREAT_PCT % HP with its side near, run from the nearest enemy for RETREAT_TIME s."""
    out = [block([HIDEOUS, 'Global("DSFLED","LOCALS",0)', SEE_ENEMY, f'HPPercentLT(Myself,{RETREAT_PCT})', side,
                  f'Range({own},{RETREAT_ALLIES})'],
                 ['SetGlobal("DSFLED","LOCALS",1)', f'SetGlobalTimer("DSFLET","LOCALS",{RETREAT_TIME})',
                  'IncrementGlobal("DSTFLE","GLOBAL",1)', 'Continue()']) for side, own, _ in SIDES]
    out.append(block([HIDEOUS, 'Global("DSFLED","LOCALS",1)', 'GlobalTimerNotExpired("DSFLET","LOCALS")',
                      'Exists(NearestEnemyOf(Myself))'],
                     step_away()))
    return out


def shout_blocks(gate):
    """Tactic 8: shout once on first sight of an enemy; one of its side that hears it and sees none walks over."""
    out = []
    for side, own, _ in SIDES:
        out.append(block([HARD_UP, *gate, side, 'Global("DSSHOUT","LOCALS",0)', SEE_ENEMY],
                         ['SetGlobal("DSSHOUT","LOCALS",1)', 'IncrementGlobal("DSTSHT","GLOBAL",1)',
                          f'Shout({SHOUT_ID})', 'Continue()']))
        out.append(block([HARD_UP, side, f'Heard({own},{SHOUT_ID})', f'!{SEE_ENEMY}'],
                         ['IncrementGlobal("DSTHRD","GLOBAL",1)', 'SetGlobal("DSANSWER","LOCALS",1)',
                          'MoveToObject(LastHeardBy(Myself))']))
    # Heard holds for one pass only: keep walking to the shouter until an enemy is in sight (a later block, such
    # as a cast, would otherwise replace the walk after one round)
    out.append(block([HARD_UP, 'Global("DSANSWER","LOCALS",1)', f'!{SEE_ENEMY}'],
                     ['MoveToObject(LastHeardBy(Myself))']))
    out.append(block([HARD_UP, 'Global("DSANSWER","LOCALS",1)', SEE_ENEMY],
                     ['SetGlobal("DSANSWER","LOCALS",0)', 'Continue()']))
    return out


def potion_blocks(game):
    """Tactic 9: once, below POTION_PCT % HP, use a carried heal item on itself."""
    return [block([HIDEOUS, SEE_ENEMY, 'Global("DSPOT","LOCALS",0)', f'HPPercentLT(Myself,{POTION_PCT})',
                   f'HasItem("{r}",Myself)'],
                  ['StopMoving()', f'UseItem("{r}",Myself)', 'SetGlobal("DSPOT","LOCALS",1)',
                   'IncrementGlobal("DSTPOT","GLOBAL",1)']) for r in HEAL_ITEMS[game]]


def fruit_blocks(game):
    """Hideous fruit: once, an enemy person without a heal item of its own is given FRUIT, undroppable."""
    base = [HIDEOUS, 'Global("DSFRUIT","LOCALS",0)', 'Allegiance(Myself,EVILCUTOFF)', 'General(Myself,1)']
    f = FRUIT[game]
    return [block(base + [f'!HasItem("{r}",Myself)' for r in HEAL_ITEMS[game]],
                  [f'CreateItem("{f}",1,0,0)', f'SetItemFlags(Myself,"{f}",{UNDROPPABLE},1)',
                   'SetGlobal("DSFRUIT","LOCALS",1)', 'IncrementGlobal("DSTFRT","GLOBAL",1)', 'Continue()']),
            block(base, ['SetGlobal("DSFRUIT","LOCALS",1)', 'Continue()'])]


# Missile weapons (task creatures-use-missile-weapons; every difficulty). DS's AI (612E:0BAD) attacks a target in reach, then an
# adjacent enemy (612E:1048), then moves; only when it can do none of these does it shoot the missile weapon in slot 2
# at an enemy in sight and range (612E:11A7). Its turn's movement has no equal here, so distance decides, as DS's own
# pointer does for the player (1587:29FA: the sword next to a creature, the missile farther): the missile weapon with
# the nearest enemy beyond MISSILE_FAR, the melee one within MISSILE_NEAR, the last one between them. actors.
# carried_items puts a launcher in slot 36 with its ammo in the quiver (11-13), a self-contained weapon in slot 37.
# LOCALS DSMISS = 1 while shooting, not IsWeaponRanged: that is false for slings and thrown weapons, and an equip that
# fails would match again on every pass and stall the script (picked_targets). Out of ammo, the engine itself goes
# back to melee.
MISSILE_NEAR, MISSILE_FAR = TOUCH_RANGE, 6
LAUNCHER_SLOT, THROWN_SLOT, QUIVER_SLOTS = 36, 37, (11, 12, 13)     # slottype.2da row names; items.LAUNCHER_WORD...


def missile_blocks(gate):
    """Equip the missile weapon with every enemy far, the melee weapon with one near (both actions are instant,
    gemrb/override/scrinst.ids, so the pass goes on with the new weapon)."""
    enemy = 'NearestEnemyOf(Myself)'
    launcher = [f'HasItemSlot(Myself,{LAUNCHER_SLOT})', f'OR({len(QUIVER_SLOTS)})'] + \
               [f'  HasItemSlot(Myself,{q})' for q in QUIVER_SLOTS]
    return [block([*gate, 'Global("DSMISS","LOCALS",0)', *can, SEE_ENEMY, f'!Range({enemy},{MISSILE_FAR})'],
                  ['SetGlobal("DSMISS","LOCALS",1)', 'EquipRanged()', 'Continue()'])
            for can in (launcher, [f'HasItemSlot(Myself,{THROWN_SLOT})'])] + \
           [block(['Global("DSMISS","LOCALS",1)', SEE_ENEMY, f'Range({enemy},{MISSILE_NEAR})'],
                  ['SetGlobal("DSMISS","LOCALS",0)', 'EquipMostDamagingMelee()', 'Continue()'])]


def medium_blocks():
    """DS2's DS320 and DS504 shoot a staff sling (no short range), DS4 throws a dagger.
    Only change the effect on crossing the boundary: a response can interrupt an attack."""
    sling = 'HasItemEquipedReal("DI00706",Myself)'
    dagger = 'HasItemEquipedReal("DI00745",Myself)'
    short = missilerange.units(missilerange.THROWN_SHORT)
    off = 'Global("DSMED","LOCALS",0)'
    on = 'Global("DSMED","LOCALS",1)'
    shooting = 'Global("DSMISS","LOCALS",1)'
    apply = ['SetGlobal("DSMED","LOCALS",1)', f'ApplySpellRES("{missilerange.MEDIUM}",Myself)', 'Continue()']
    clear = ['SetGlobal("DSMED","LOCALS",0)', f'ApplySpellRES("{missilerange.CLEAR}",Myself)', 'Continue()']
    out = [block([shooting, off, sling], apply),
           block([on, '!' + shooting], clear),
           block([on, '!' + sling, '!' + dagger], clear)]
    # DS4 can already be throwing with LastTargetedBy empty. In that case use the
    # same nearest enemy as the weapon switch, including on the first attack.
    last = 'LastTargetedBy(Myself)'
    missing = ['OR(2)', f'  !Exists({last})', f'  StateCheck({last},2048)']
    for who, tests in ((last, [f'Exists({last})', f'!StateCheck({last},2048)']),
                       ('NearestEnemyOf(Myself)', [*missing, SEE_ENEMY])):
        near = f'PersonalSpaceDistance({who},{short})'
        out += [block([shooting, off, dagger, *tests, '!' + near], apply),
                block([on, dagger, *tests, near], clear)]
    out.append(block([on, dagger, *missing, '!' + SEE_ENEMY], clear))
    return out


def archer_blocks(gate):
    """Tactic 11: a ranged weapon equipped and an enemy close: run from it for STEP_TIME s, at most every
    STEP_TIME + ARCHER_WAIT s."""
    enemy = 'NearestEnemyOf(Myself)'
    return [block([HARD_UP, *gate, 'IsWeaponRanged(Myself)', SEE_ENEMY, f'Range({enemy},{ARCHER_RANGE})',
                   '!GlobalTimerNotExpired("DSARCW","LOCALS")'],
                  [f'SetGlobalTimer("DSARCW","LOCALS",{STEP_TIME + ARCHER_WAIT})',
                   f'SetGlobalTimer("DSARCT","LOCALS",{STEP_TIME})', 'IncrementGlobal("DSTARC","GLOBAL",1)',
                   'Continue()']),
            block([HARD_UP, 'GlobalTimerNotExpired("DSARCT","LOCALS")', SEE_ENEMY],
                  step_away())]


def guard_blocks(gate):
    """Tactic 12: one of its 3 nearest of its side within GUARD_REACH casting, an enemy within GUARD_CLOSE of it
    (NextTriggerObject makes the ally the Sender): attack that enemy."""
    out = []
    for side, own, _ in SIDES:
        for n in range(1, 4):
            a = nth_own(n, own)
            out.append(block([HIDEOUS, *gate, side, f'Range({a},{GUARD_REACH})', f'AnimState({a},{CAST_STANCE})',
                              f'NextTriggerObject({a})', f'Range(NearestEnemyOf(Myself),{GUARD_CLOSE})',
                              f'Detect(NearestEnemyOf({a}))'],
                             ['IncrementGlobal("DSTGRD","GLOBAL",1)', f'Attack(NearestEnemyOf({a}))']))
    return out


def spread_blocks(gate):
    """Tactic 14: the nearest enemy out of reach with two of its side next to it: attack the second nearest."""
    e1, e2 = nth_enemy(1), nth_enemy(2)
    # Entering melee range makes this block false. Give Attack one round to
    # reach its target before the default nearest-enemy attack can replace it.
    return [block([HIDEOUS, *gate, side, SEE_ENEMY, f'!Range({e1},{SPREAD_REACH})', f'NextTriggerObject({e1})',
                   f'Range(SecondNearest({own}),{SPREAD_REACH})', f'Detect({e2})'],
                  ['IncrementGlobal("DSTSPR","GLOBAL",1)', 'IncrementGlobal("DSTATK","GLOBAL",1)',
                   'SetGlobalTimer("DSSPREAD","LOCALS",6)', f'Attack({e2})'])
            for side, own, _ in SIDES]


def wasted_blocks(s, game, aimed):
    """Tactic 13: spell s does not roll when its target already suffers it (the nearest enemy; an area spell's
    fallback target when it rolled for that one)."""
    if s not in WASTED[game]:
        return []
    who = [(f'Global("{aim_var(s)}","LOCALS",0)', 'NearestEnemyOf(Myself)'),
           (f'Global("{aim_var(s)}","LOCALS",2)', AIM2)] if aimed else [('', 'NearestEnemyOf(Myself)')]
    return [block([HARD_UP, 'Global("DSROLL","LOCALS",1)', f'GlobalGT("{roll(s)}","GLOBAL",0)'] + ([c] if c else []) +
                  [WASTED[game][s].format(t)],
                  [f'SetGlobal("{roll(s)}","GLOBAL",0)', 'IncrementGlobal("DSTWST","GLOBAL",1)', 'Continue()'])
            for c, t in who]


def step_blocks(sids, game):
    """Tactic 3: with a non-touch spell picked and an enemy close, step back STEP_TIME s before the cast."""
    far = [s for s in sids if not touch(s, game)]
    return [block(['Global("DSSTEP","LOCALS",0)', f'Range(NearestEnemyOf(Myself),{STEP_RANGE})',
                   f'OR({len(far)})'] + [f'  Global("DSPICK","LOCALS",{s})' for s in far],
                  ['SetGlobal("DSSTEP","LOCALS",1)', f'SetGlobalTimer("DSSTPT","LOCALS",{STEP_TIME})',
                   'IncrementGlobal("DSTSTP","GLOBAL",1)', 'Continue()']),
            block(['Global("DSSTEP","LOCALS",1)', 'GlobalTimerNotExpired("DSSTPT","LOCALS")',
                   'GlobalGT("DSPICK","LOCALS",0)', SEE_ENEMY],
                  step_away())]


CAN_CAST = '!StateCheck(Myself,4096)'       # STATE_SILENCED: DS2's Can't Cast takes spells from a creature's choices
#                                            (DSUN.EXE file 0x8524C), not its powers; a refused SpellRES spends the copy


def cast_actions(s, who, extra=()):
    """The cast; `extra` (tactic counters) runs first, the rest after the cast as before."""
    return [*extra, 'StopMoving()', f'SpellRES("{res(s)}",{who})', 'SetGlobal("DSPICK","LOCALS",0)',
            'SetGlobal("DSSTEP","LOCALS",0)', f'IncrementGlobal("DSC{s:03d}","GLOBAL",1)']


def aimed_cast_blocks(s, game):
    """Tactic 5 for area spell s (Hideous): the nearest of the 5 nearest enemies with 2, else 1, of its side in reach."""
    n_reach, out = area_reach(s, game), []
    for near in ('SecondNearest({})', '{}'):
        for n in range(1, len(NTH) + 1):
            e = nth_enemy(n)
            for side, _, foes in SIDES:
                out.append(block([HIDEOUS, f'Global("DSPICK","LOCALS",{s})', side, f'Detect({e})',
                                  f'!Range({e},{n_reach})', f'NextTriggerObject({e})',
                                  f'Range({near.format(foes)},{n_reach})', f'NextTriggerObject({e})',
                                  f'!Range(NearestEnemyOf(Myself),{n_reach})'],
                                 cast_actions(s, e, ['IncrementGlobal("DSTAIM","GLOBAL",1)'])))
    return out


def out_path(game='ds1'):
    return OUT_DS2 if game == 'ds2' else OUT


def weights(game='ds1'):
    return {**DS2_WEIGHTS, **DS2_PORT_WEIGHTS} if game == 'ds2' else WEIGHTS


def heal_blocks():
    """DS2: heal a hurt ally or itself (the rule at DS2_HEALS), once a round (the cast timer), before the pick."""
    out = []
    sides = (('Allegiance(Myself,EVILCUTOFF)', '[EVILCUTOFF]'), ('Allegiance(Myself,GOODCUTOFF)', '[GOODCUTOFF]'))
    nth = ('', 'SecondNearest', 'ThirdNearest', 'FourthNearest', 'FifthNearest')[:HEAL_ALLIES]
    for pct in HEAL_TIERS:
        for side, spec in sides:
            for who in ['Myself'] + [f'{f}({spec})' if f else spec for f in nth]:
                for sid, lost in DS2_HEALS:
                    out.append(block([CAN_CAST, f'HaveSpellRES("{res(sid)}")', side, SEE_ENEMY,
                                      f'!GlobalTimerNotExpired("{TIMER}","LOCALS")', f'HPGT({who},0)',
                                      f'HPPercentLT({who},{pct})', f'HPLostGT({who},{lost - 1})'],
                                     # the timer after the cast: a heal is a touch spell, and with the timer
                                     # running its block fails while the healer walks up, so it attacked instead
                                     ['StopMoving()', f'SpellRES("{res(sid)}",{who})',
                                      f'SetGlobalTimer("{TIMER}","LOCALS",{ROUND})',
                                      f'IncrementGlobal("DSH{sid:03d}","GLOBAL",1)']))
    return out


MONS_SPENT = {289, 290, 291, 293, 27}  # codes 1-4 (4 unused), 6 and 17


def mons_attempt(pid, ready):
    """Return attempt blocks and the additional cast tests for one eligible target.

    A miss leaves DSCASTRD free for normal spells. Cache the decision until the next
    round so an attack or a change of aim cannot buy a fresh roll. The phase is local
    to the creature, advancing on eligible turns (DS2's shared cycle runs 0..10).
    """
    if pid in MONS_SPENT or pid == 304:  # HP gate only, or code 15 always tries
        return [], []
    due = ready + ['!GlobalTimerNotExpired("DSMONRD","LOCALS")']
    timer = f'SetGlobalTimer("DSMONRD","LOCALS",{ROUND})'
    roll = 'SetGlobalRandom("DSMOND","LOCALS",1,4,1)'  # 1d4 + 1
    passed = ['Global("DSMOND","LOCALS",5)']
    if pid not in (298, 300):
        return [block(due, [timer, roll])], passed

    # Record the decision before advancing. IncrementGlobal queues, so evaluate
    # the cast on the next script pass, after the response has completed.
    phase = 4 if pid == 298 else 0
    advance = 'IncrementGlobal("DSMONPH","LOCALS",1)'
    ordinary = 'SetGlobal("DSMOND","LOCALS",0)' if pid == 298 else roll
    return [
        block(due + [f'Global("DSMONPH","LOCALS",{phase})'],
              [timer, 'SetGlobal("DSMOND","LOCALS",5)', advance]),
        block(due + ['Global("DSMONPH","LOCALS",10)'],
              [timer, ordinary, 'SetGlobal("DSMONPH","LOCALS",0)']),
        block(due, [timer, ordinary, advance]),
    ], passed


def mons_blocks(gate, iso_areas=()):
    """DS2 monster powers (spells.MONS_OWN, the special-attack code's mode 0; ds2-monster-attack-powers): a
    creature with its power memorised (one copy, actors.mons_powers) uses it at the nearest enemy before its
    spells, once a round (the cast timer); a touch power with the enemy in reach, an area power with the same aim
    check as area spells, a power centred on the caster with an enemy inside it. DS2.EXE ovr29+0x41D and
    +0x549 gate and consume codes 1-4, 6 and 17. Other powers keep their memorised copy."""
    enemy, out = 'NearestEnemyOf(Myself)', []
    for pid in sorted(set(spells.MONS_OWN.values())):
        r = spells.mons_resref(pid)
        base = gate + [SEE_ENEMY, f'!GlobalTimerNotExpired("{TIMER}","LOCALS")', f'HaveSpellRES("{r}")']
        if pid in MONS_SPENT:
            base.append('HPPercentLT(Myself,50)')
        if pid in spells.MONS_SELF:
            who, aims = 'Myself', [[f'Range({enemy},{area_reach(pid, "mons")})']]
        else:
            who, aims = enemy, area_conds(pid, 'mons')
            if spells.MONS[pid][3] < 0:
                base.extend(touch_checks(enemy, iso_areas))
        for aim in aims:
            attempts, tests = mons_attempt(pid, base + aim)
            out.extend(attempts)
            cast = base + aim + tests
            start = [f'SetGlobalTimer("{TIMER}","LOCALS",{ROUND})', 'StopMoving()']
            count = [f'IncrementGlobal("DSM{pid:03d}","GLOBAL",1)']
            if pid in spells.MONS_PSI:
                # Zero always resists. Cast the mark-only version and keep Blast.
                out.append(block(cast + ['Global("DSPSLAST","GLOBAL",0)'], start + [
                    'ChangeStatGlobal(Myself,"GLOBALDSPSLAST",163,0)',
                    f'SpellNoDecRES("{r}Z",{who})'] + count))
                start.append('ChangeStatGlobal(Myself,"GLOBALDSPSLAST",163,0)')
            action = 'SpellRES' if pid in MONS_SPENT else 'SpellNoDecRES'
            out.append(block(cast, start + [f'{action}("{r}",{who})'] + count))
    return out


def order(game='ds1'):
    return DS2_ORDER if game == 'ds2' else ORDER


def block(triggers, actions):
    return 'IF\n' + ''.join(f'  {t}\n' for t in triggers) + 'THEN\n  RESPONSE #100\n' + \
        ''.join(f'    {a}\n' for a in actions) + 'END\n'


def castable(game='ds1'):
    skip = DS2_NOT_AT_ENEMY if game == 'ds2' else ()
    return [s for s in order(game) if weights(game).get(s, 0) > 0 and s not in skip and not any_side_buff(s, game)]


def touch(sid, game='ds1'):
    return (spells.DS2_SPELLS if game == 'ds2' else spells.SPELLS)[sid][3] < 0


def res(sid):
    return f'DSSP{sid:03d}'


def roll(sid):
    return f'DSR{sid:03d}'


def aim_var(sid):
    """LOCALS: 2 when area spell sid rolled for the second nearest enemy (the fallback target), else 0."""
    return f'DSA{sid:03d}'


def psi_costs(p):
    """[(extra triggers, PSP cost)] of power p for the casting monster (psionics.md "Using a power", step 1)."""
    if p == ENHANCED_STRENGTH:          # (24 - Str) x 2, by the caster's Strength
        return [([f'CheckStat(Myself,{st},{IE_STR})'], (24 - st) * 2) for st in range(1, 24)] + \
            [([f'CheckStatGT(Myself,23,{IE_STR})'], 0)]
    if p in DOMINATION:                 # by the target's level: below 6: 3, below 11: 8, below 16: 13, else 18
        out, lo = [], None
        for hi, c in ((6, 3), (11, 8), (16, 13), (None, 18)):
            t = ([f'!LevelLT(NearestEnemyOf(Myself),{lo})'] if lo else []) + \
                ([f'LevelLT(NearestEnemyOf(Myself),{hi})'] if hi else [])
            out.append((t, c))
            lo = hi
        return out
    return [([], PSI_COST[p])]


def psi_range(p):
    """Range n (search-map units, 16 px) of power p's use: its SPL range (spells.ie_range; a reach: TOUCH_RANGE),
    None for a self power. DS uses a draw only with the target within range (8BEB:0850), else drops it."""
    if p in PSI_SELF:
        return None
    return TOUCH_RANGE if p in PSI_TOUCH else spells.ie_range(p, 1, 'psi')


def psi_check_blocks(s, ds2=False):
    """The power check of a monster with psionic set s (psionics.md "Using a power", step 2; 6698:0CED), for its
    GENERAL-slot init script (actors.psi_script), which runs before DSCOMBAT in the same pass: once per draw
    (DSPSI > 0, LOCALS DSPSF 0) it reads the d20 that DSCOMBAT rolled with the draw (DSPSR) and sets DSPSF 1 (passed)
    or 2 (failed). Score = the drawn power's ability (CheckStatLT on the caster's current stat) + its modifier (a
    monster's rank is 1); 20 always fails, 1 always succeeds. GLOBAL DSPSFORCE 1 / 2 forces a pass / fail."""
    new, out = 'Global("DSPSF","LOCALS",0)', []
    # Keep the d20 in the instant check cascade. Failure replaces it with zero in the same pass.
    clear = ['SetGlobal("DSPSLAST","GLOBAL",0)'] if ds2 else []
    if ds2:
        for r in range(1, 21):
            out.append(block(['GlobalGT("DSPSI","LOCALS",0)', new, f'Global("DSPSR","LOCALS",{r})'],
                             [f'SetGlobal("DSPSLAST","GLOBAL",{r})', 'Continue()']))
    for force in (1, 2):
        out.append(block(['GlobalGT("DSPSI","LOCALS",0)', new, f'Global("{PSI_FORCE}","GLOBAL",{force})'],
                         (clear if force == 2 else []) + [f'SetGlobal("DSPSF","LOCALS",{force})', 'Continue()']))
    out.append(block(['GlobalGT("DSPSI","LOCALS",0)', new, 'Global("DSPSR","LOCALS",20)'],
                     clear + ['SetGlobal("DSPSF","LOCALS",2)', 'Continue()']))
    row = (creature_spells.DS2_PSI_SETS if ds2 else creature_spells.PSI_SETS)[s]
    for (ab, mod) in sorted({PSI_CHECK[p] for p in row}):
        slots = [i + 2 for i, p in enumerate(row) if PSI_CHECK[p] == (ab, mod)]
        drawn = [f'Global("DSPSI","LOCALS",{slots[0]})'] if len(slots) == 1 else \
            [f'OR({len(slots)})'] + [f'  Global("DSPSI","LOCALS",{v})' for v in slots]
        for r in range(2, 20):          # fails when ability + mod < r
            if r - mod > 1:
                out.append(block([f'Global("DSPSR","LOCALS",{r})', new] + drawn +
                                 [f'CheckStatLT(Myself,{r - mod},{ABILITY_STATS[ab]})'],
                                 clear + ['SetGlobal("DSPSF","LOCALS",2)', 'Continue()']))
    out.append(block(['GlobalGT("DSPSI","LOCALS",0)', new], ['SetGlobal("DSPSF","LOCALS",1)', 'Continue()']))
    return out


def psi_check_sim(blocks, slot, roll_, ab, score, force):
    """--selftest: the DSPSF that psi_check_blocks leave for drawn slot `slot`, d20 `roll_`, the drawn power's
    ability `ab` at `score` (every other ability 0) and GLOBAL DSPSFORCE `force` (each block Continue()s)."""
    import re
    var = {'DSPSI': slot, 'DSPSF': 0, 'DSPSR': roll_, PSI_FORCE: force}

    def true(t):
        m = re.match(r'(Global|GlobalGT)\("(\w+)","\w+",(\d+)\)$', t)
        if m:
            v = var[m[2]]
            return v == int(m[3]) if m[1] == 'Global' else v > int(m[3])
        m = re.match(r'CheckStatLT\(Myself,(\d+),(\d+)\)$', t)
        return (score if int(m[2]) == ABILITY_STATS[ab] else 0) < int(m[1])
    for b in blocks:
        trig = b.split('THEN')[0].split('\n')[1:-1]
        ok, i = True, 0
        while i < len(trig):
            t = trig[i].strip()
            if t.startswith('OR('):
                n = int(t[3:-1])
                ok &= any(true(x.strip()) for x in trig[i + 1:i + 1 + n])
                i += 1 + n
            else:
                ok &= true(t)
                i += 1
        if ok:
            var['DSPSF'] = int(re.search(r'SetGlobal\("DSPSF","LOCALS",(\d)\)', b)[1])
    return var['DSPSF']


def psi_blocks(sids, iso_areas=(), ds2=False):
    """Monster psionics (DS1 6466:0453, DS2 file 0x875F4). A monster whose init
    script (actors.psi_script, GENERAL slot) set LOCALS DSPSET (its set) and DSPSP (its pool) and that has no set
    spell memorised (DS tries its spells first) draws one byte from its set once a round (the cast timer):
    DSPSI = 2..11 (slot + 2), with the power check's d20 DSPSR (psi_check_blocks sets DSPSF from it next pass). The
    drawn power is used at the nearest enemy (self powers on itself) only within its range (psi_range) and if the
    pool pays its cost; SpellNoDecRES spends no memorised copy, the cost comes off DSPSP after the cast, and GLOBAL
    DSU<id> counts the uses, DSUSES all uses (scenarios). A failed check pays half the cost and casts nothing (GLOBAL
    DSF<id>, DSFAILS). A draw that cannot be used (out of range, the pool short) is dropped."""
    enemy = 'NearestEnemyOf(Myself)'
    sets = creature_spells.DS2_PSI_SETS if ds2 else creature_spells.PSI_SETS
    draws = [(f'Global("DSPSET","LOCALS",{s})', len(row)) for s, row in sets.items()] if ds2 else [
        ('GlobalGT("DSPSET","LOCALS",0)', 10)]
    out = [block([SEE_ENEMY, f'!GlobalTimerNotExpired("{TIMER}","LOCALS")', test]
                 + [f'!HaveSpellRES("{res(s)}")' for s in sids],
                 [f'SetGlobalTimer("{TIMER}","LOCALS",{ROUND})', f'SetGlobalRandom("DSPSI","LOCALS",1,{size},1)',
                  'SetGlobalRandom("DSPSR","LOCALS",1,20,0)', 'SetGlobal("DSPSF","LOCALS",0)'])
           for test, size in draws]
    for s, row in sorted(sets.items()):
        for p in sorted(set(row)):
            slots = [i + 2 for i, q in enumerate(row) if q == p]
            who = 'Myself' if p in PSI_SELF else enemy
            cond = [f'Global("DSPSET","LOCALS",{s})', SEE_ENEMY]
            cond += [f'Global("DSPSI","LOCALS",{slots[0]})'] if len(slots) == 1 else \
                [f'OR({len(slots)})'] + [f'  Global("DSPSI","LOCALS",{v})' for v in slots]
            if p in PSI_TOUCH:
                cond.extend(touch_checks(enemy, iso_areas))
            elif psi_range(p):
                cond.append(f'Range({enemy},{psi_range(p)})')
            for extra, cost in psi_costs(p):
                gate = cond + extra + ([f'GlobalGT("DSPSP","LOCALS",{cost - 1})'] if cost else [])
                pay = [f'IncrementGlobal("DSPSP","LOCALS",{-cost})'] if cost else []
                # Copy the kept d20 for DSPDEF in the cast queue, after the instant check cascade.
                kept = ['ChangeStatGlobal(Myself,"LOCALSDSPSR",163,0)'] if p in spells.PSI_ATTACK else []
                out.append(block(gate + ['Global("DSPSF","LOCALS",1)'],
                                 ['StopMoving()'] + kept + [f'SpellNoDecRES("DSPS{p}",{who})'] + pay +
                                 [f'IncrementGlobal("DSU{p}","GLOBAL",1)', 'IncrementGlobal("DSUSES","GLOBAL",1)',
                                  'SetGlobal("DSPSI","LOCALS",0)']))
                # a failed check pays half the cost and does nothing (psionics.md "Using a power", step 3)
                half = [f'IncrementGlobal("DSPSP","LOCALS",{-(cost // 2)})'] if cost // 2 else []
                out.append(block(gate + ['Global("DSPSF","LOCALS",2)'],
                                 half + [f'IncrementGlobal("DSF{p}","GLOBAL",1)',
                                         'IncrementGlobal("DSFAILS","GLOBAL",1)', 'SetGlobal("DSPSI","LOCALS",0)']))
    out.append(block(['GlobalGT("DSPSI","LOCALS",0)'], ['SetGlobal("DSPSI","LOCALS",0)', 'Continue()']))
    return out


def haste_block():
    """DS2 Haste has EXE weight zero and no set uses it. Give a supplied copy priority after heals."""
    ally = '[EVILCUTOFF]'  # nearest hostile other than the caster
    # Keep a Range 30 buffer around the square (240 px half-side) for movement during casting.
    # This extends beyond sight (28), so check party slots directly too.
    clear = [test for foe in [NEAREST, *(f'Player{i}' for i in range(1, 7))]
             for test in (f'NextTriggerObject({ally})', f'!Range({foe},30)')]
    return block(['HaveSpellRES("DSSP030")', CAN_CAST, 'Allegiance(Myself,EVILCUTOFF)',
                  f'!GlobalTimerNotExpired("{TIMER}","LOCALS")', SEE_ENEMY,
                  f'Detect({ally})', f'HPGT({ally},0)', f'!StateCheck({ally},32768)', *clear],
                 ['StopMoving()', f'SpellRES("DSSP030",{ally})',
                  f'SetGlobalTimer("{TIMER}","LOCALS",{ROUND})',
                  'IncrementGlobal("DSC030","GLOBAL",1)'])


def shell_blocks(who):
    """DS2 ovr4 0x5C742/0x5CF2B. Cancel the equipped enchantment once even
    when both actors carry Shell."""
    weapon = spells.SCRIPTING_STATE1 + spells.SHELL_WEAPON
    shell = spells.SCRIPTING_STATE1 + spells.SHELL
    applied = spells.SCRIPTING_STATE1 + spells.SHELL_PENALTY
    own = f'CheckStat({who},1,{shell})'
    target = f'CheckStat(LastTargetedBy({who}),1,{shell})'
    clear = f'ApplySpellInstant("D2AMS0",{who})'
    out = []
    for bonus in spells.SHELL_BONUSES:
        for code, tests in ((bonus + 4, [own]), (bonus, ['!' + own, target])):
            out.append(block([f'CheckStat({who},{bonus},{weapon})', *tests,
                              f'!CheckStat({who},{code},{applied})'],
                             [clear, f'ApplySpellInstant("D2AMS{code}",{who})', 'Continue()']))
    cleanup = [block([f'CheckStatGT({who},0,{applied})', *tests], [clear, 'Continue()'])
               for tests in ([f'CheckStat({who},0,{weapon})'], ['!' + own, '!' + target])]
    # DSCOMBAT stops the creature's current Attack when a new block matches.
    # LastTarget is then empty until the next Attack. Never let Continue()
    # reach cleanup immediately after applying a target-dependent penalty.
    return ''.join(cleanup + out if who == 'Myself' else out + cleanup)


def baf(game='ds1', iso_areas=()):
    sids, w = castable(game), weights(game)
    floor = MIN_ROLL[game] + 1 if MIN_ROLL[game] else 0      # DSRnnn = roll + 2
    enemy = 'NearestEnemyOf(Myself)'
    out = [HEAD + (HEAD_DS2 if game == 'ds2' else '')]
    gate = PARTY_GATE if game == 'ds2' else []
    if game == 'ds2':
        out.append(shell_blocks('Myself'))
    out += [fought_block(game), ward_block()]
    if game == 'ds2':
        out += heal_blocks()
        out.append(haste_block())
    out += fruit_blocks(game) + shout_blocks(gate) + potion_blocks(game)
    out += retreat_blocks()     # a fleeing creature runs before it uses an attack power
    if game == 'ds2':
        out += mons_blocks(gate, iso_areas)
    # an OR of the castable spells, not HaveAnySpells() (works since GemRB #2632): creatures also memorise spells
    # this pick never casts (DS1 Cause Disease, weight 0; DS2 heals and weight-0 spells, in 26 of 34 DS2 casters),
    # and once only those are left HaveAnySpells() stays true, so this block would rerun every round with nothing
    # to roll and reset the cast timer the psionic draw needs (dscombat-haveanyspells)
    out.append(block(gate + [CAN_CAST, SEE_ENEMY, f'!GlobalTimerNotExpired("{TIMER}","LOCALS")',
                      f'OR({len(sids)})'] + [f'  HaveSpellRES("{res(s)}")' for s in sids],
                     [f'SetGlobalTimer("{TIMER}","LOCALS",{ROUND})', 'SetGlobal("DSPICK","LOCALS",0)']
                     + [f'SetGlobal("{roll(s)}","GLOBAL",0)' for s in sids]
                     + ['SetGlobal("DSROLL","LOCALS",1)', 'Continue()']))
    for s in sids:
        cond = ['Global("DSROLL","LOCALS",1)', f'HaveSpellRES("{res(s)}")']
        if touch(s, game):
            cond.extend(touch_checks(enemy, iso_areas))
        aims = [([f'Detect({AIM2})'] + r + a, [f'SetGlobal("{aim_var(s)}","LOCALS",2)'])
                for r in range_conds(s, game, AIM2) for a in area_conds(s, game, AIM2)] if area_reach(s, game) else []
        reset = [f'SetGlobal("{aim_var(s)}","LOCALS",0)'] if aims else []
        aims += [(r + a, reset) for r in range_conds(s, game) for a in area_conds(s, game)]
        for aim, mark in aims:     # the fallback target's blocks first: the nearest enemy's override them
            out.append(block(cond + aim, [f'SetGlobalRandom("{roll(s)}","GLOBAL",1,{w[s]},1)', *mark, 'Continue()']))
            # tactic 6: on Hideous the score is the weight itself (the most a roll can give)
            out.append(block([HIDEOUS] + cond + aim, [f'SetGlobal("{roll(s)}","GLOBAL",{w[s] + 1})', *mark,
                                                      'Continue()']))
        out += wasted_blocks(s, game, bool(area_reach(s, game)))
    for i, s in enumerate(sids):
        cond = ['Global("DSROLL","LOCALS",1)', f'GlobalGT("{roll(s)}","GLOBAL",{floor})']
        cond += [f'GlobalsGT("{roll(s)}","{roll(t)}")' for t in sids[:i]]
        cond += [f'!GlobalsLT("{roll(s)}","{roll(t)}")' for t in sids[i + 1:]]
        out.append(block(cond, [f'SetGlobal("DSPICK","LOCALS",{s})', 'Continue()']))
    out.append(block(['Global("DSROLL","LOCALS",1)'], ['SetGlobal("DSROLL","LOCALS",0)']))
    out += step_blocks(sids, game)
    for s in sids:
        if area_reach(s, game):
            out += aimed_cast_blocks(s, game)
            if hits_caster(s, game):
                # The step can change both distances and enemy order. Keep a safe fallback
                # pick, or switch to it if the nearest is now too close. Recheck both sides.
                pick = [f'Global("DSPICK","LOCALS",{s})']
                second = [f'Detect({AIM2})', 'OR(2)', f'  Global("{aim_var(s)}","LOCALS",2)',
                          f'  Range({enemy},{area_reach(s, game)})']
                out.append(block(pick + second + area_conds(s, game, AIM2)[0],
                                 cast_actions(s, AIM2, ['IncrementGlobal("DSAIM2","GLOBAL",1)'])))
                out.append(block(pick + [SEE_ENEMY] + area_conds(s, game)[0], cast_actions(s, enemy)))
                out.append(block(pick, ['SetGlobal("DSPICK","LOCALS",0)', 'SetGlobal("DSSTEP","LOCALS",0)']))
                continue
            out.append(block([f'Detect({AIM2})', f'Global("DSPICK","LOCALS",{s})', f'Global("{aim_var(s)}","LOCALS",2)'],
                             cast_actions(s, AIM2, ['IncrementGlobal("DSAIM2","GLOBAL",1)'])))
        elif not touch(s, game):            # tactics 1 and 2: the picked target
            waste = [f'!{WASTED[game][s].format("{}")}'] if s in WASTED[game] else []   # tactic 13
            for conds, e, count in picked_targets():
                out.append(block([f'Global("DSPICK","LOCALS",{s})'] + conds + [w_.format(e) for w_ in waste],
                                 cast_actions(s, e, count)))
        out.append(block([SEE_ENEMY, f'Global("DSPICK","LOCALS",{s})'], cast_actions(s, enemy)))
    out += psi_blocks(sids, iso_areas, game == 'ds2')
    out += missile_blocks(gate)
    if game == 'ds2':
        out += medium_blocks()
    out += archer_blocks(gate) + guard_blocks(gate)
    for conds, e, count in picked_targets():
        out.append(block(gate + conds, count + [f'Attack({e})']))   # counters first: Attack never ends
    out += spread_blocks(gate)
    # Prefer a standing enemy over a knocked-out one (STATE_HELPLESS = 32, DSDeathBand.py): foes locked on a
    # knocked-out PC let standing PCs keep hitting them (ds1-arena-foe-ignores-attacker).
    for n in range(1, len(NTH) + 1):
        e = nth_enemy(n)
        out.append(block(gate + [f'Detect({e})', f'!StateCheck({e},32)', '!GlobalTimerNotExpired("DSSPREAD","LOCALS")'],
                         [f'Attack({e})']))
    out.append(block(gate + [SEE_ENEMY, '!GlobalTimerNotExpired("DSSPREAD","LOCALS")'], [f'Attack({enemy})']))
    out += faction_blocks(gate)
    out += pursue_blocks()
    return '\n'.join(out)


def ds_pick(have, rng, game='ds1'):
    """DS's rule (DS1: Battle.Ai.cs TrySpells; DS2: DSUN.EXE file 0x5eeb6) for spells `have` in the creature's
    order: DS1 takes any roll above the last best (-1), DS2 starts at best 0, so a roll of 0 is never cast."""
    best, best_roll = None, MIN_ROLL[game] - 1
    for s in have:
        w = weights(game).get(s, 0)
        if w <= 0:
            continue
        r = rng.randint(0, w - 1)
        if r > best_roll:
            best, best_roll = s, r
    return best


def script_pick(have, rng, game='ds1'):
    """The generated S and P blocks, evaluated as GemRB would (unsigned GLOBAL compares)."""
    sids, w = castable(game), weights(game)
    floor = MIN_ROLL[game] + 1 if MIN_ROLL[game] else 0
    v = {s: 0 for s in sids}
    for s in sids:
        if s in have:
            v[s] = rng.randint(1, w[s]) + 1
    picks = [s for i, s in enumerate(sids)
             if v[s] > floor and all(v[s] > v[t] for t in sids[:i]) and all(not v[s] < v[t] for t in sids[i + 1:])]
    assert len(picks) <= 1, picks
    return picks[0] if picks else None


def ds2_exe_matrix():
    """DS2 DSUN.EXE's 3 hostility bitmask pairs (0x2383b-0x238ca), or None without a DS2 install."""
    try:
        import creature_spells
        exe = open(creature_spells.exe_path(True), 'rb').read()
    except (OSError, AttributeError, ImportError):
        return None
    masks, chunk, i = [], exe[DS2_MATRIX_OFF:DS2_MATRIX_OFF + 0x98], 0
    while i < len(chunk) - 8 and len(masks) < 6:
        if chunk[i:i + 6] == b'\xb8\x01\x00\xd3\xe0\xa9':
            imm = int.from_bytes(chunk[i + 6:i + 8], 'little')
            masks.append({b for b in range(12) if imm & (1 << b)})
            i += 8
        else:
            i += 1
    assert len(masks) == 6, masks
    return [(masks[0], masks[1]), (masks[2], masks[3]), (masks[4], masks[5])]


def ds2_exe_weights():
    """DS2 DSUN.EXE's 235 SpellWeights ([SPIN id - 1], signed), or None without a DS2 install."""
    try:
        import creature_spells
        exe = open(creature_spells.exe_path(True), 'rb').read()
    except (OSError, AttributeError, ImportError):
        return None
    return {i + 1: (b - 256 if b > 127 else b) for i, b in enumerate(exe[DS2_WEIGHTS_OFF:DS2_WEIGHTS_OFF + 235])}


def compare(game, sets, rng, n=40000):
    for have in sets:
        have = [s for s in order(game) if s in have]
        ds, sc = {}, {}
        for _ in range(n):
            a, b = ds_pick(have, rng, game), script_pick(have, rng, game)
            ds[a] = ds.get(a, 0) + 1
            sc[b] = sc.get(b, 0) + 1
        for k in set(ds) | set(sc):
            d, s = ds.get(k, 0) / n, sc.get(k, 0) / n
            assert abs(d - s) < 0.015, (game, have, k, d, s)
        print(f'  {game} ' + ', '.join(f'{k}: {sc.get(k, 0) / n:.3f}' for k in sorted(sc, key=str)), 'for', have)


def selftest():
    import items      # here: it needs numpy and the 3D modules, the generator does not
    import json
    import paths
    rng = random.Random(1)
    # Celgor's set 1 (Magic Missile, Melf's Acid Arrow, Fireball, Ice Storm, Cone of Cold) in the script's order
    compare('ds1', ([28, 46, 59, 9, 19], [9, 19], [73, 96, 98], [98], [87, 79]), rng)
    # DS2 set 7 (Draxan), set 8 (Templar), set 4 (VA Member), a lone weight-6 spell (Magic Stone: none 1 in 6)
    import creature_spells
    sets = creature_spells.CastRules('ds2').sets
    compare('ds2', ([s for s in sets[7] if s not in DS2_NOT_AT_ENEMY], sets[8], sets[4], [122]), rng)
    assert script_pick([98], rng) is None
    for game in ('ds1', 'ds2'):
        text = baf(game)
        heals = len(HEAL_TIERS) * 2 * (1 + HEAL_ALLIES) * len(DS2_HEALS) if game == 'ds2' else 0
        powers = mons_blocks(PARTY_GATE) if game == 'ds2' else []
        if game == 'ds2':
            for pid in spells.MONS_OWN.values():
                action = 'SpellRES' if pid in MONS_SPENT else 'SpellNoDecRES'
                assert f'{action}("{spells.mons_resref(pid)}"' in text
        shots = missile_blocks(PARTY_GATE if game == 'ds2' else [])
        for b in powers + shots:    # the spell checks below count the spell blocks only
            assert b in text
            text = text.replace(b, '')
        # each psionic touch power has a use block and a failed-check block
        rows = creature_spells.PSI_SETS if game == 'ds1' else creature_spells.DS2_PSI_SETS
        psi_touch = 2 * sum(p in PSI_TOUCH for r in rows.values() for p in set(r))
        areas = [area_reach(s, game) for s in castable(game) if area_reach(s, game)]
        single = [s for s in castable(game) if not touch(s, game) and not area_reach(s, game)]
        # tactics: 2 tiers x 5 targets x 2 sides aimed casts per area spell, 5 picks (casting, 2 helpless, wounded,
        # caster) x 5 targets per single-target one (+1 per area spell: the fallback cast at the second nearest enemy)
        assert len(picked_targets()) == 25
        assert text.count(' SpellRES(') == len(castable(game)) + heals + (game == 'ds2') + 21 * len(areas) + 25 * len(single)
        # an area spell's reach can equal TOUCH_RANGE (Flame Strike's 4): its first aim block has that Range too;\n        # each roll block has a tactic-6 copy
        # roll blocks: one per range band (range_conds) and aim (area_conds), each with a tactic-6 copy
        aims = {s: [r + a for r in range_conds(s, game) for a in area_conds(s, game)] for s in castable(game)}
        near = f'Range(NearestEnemyOf(Myself),{TOUCH_RANGE})'
        recheck = [s for s in castable(game) if hits_caster(s, game)]
        assert text.count(f'  {near}') == sum(area_reach(s, game) == TOUCH_RANGE for s in recheck) + \
            2 * sum(touch(s, game) for s in castable(game)) + psi_touch + \
            2 * sum(aim.count(near) for s in castable(game) for aim in aims[s])
        # Each roll has a tactic-6 copy. DS1 bursts and lines also recheck each target once at cast.
        area_sids = [s for s in castable(game) if area_reach(s, game)]
        fallback = {s: [r + a for r in range_conds(s, game, AIM2) for a in area_conds(s, game, AIM2)]
                    for s in area_sids}
        assert text.count('NextTriggerObject(NearestEnemyOf(Myself))') == \
            8 * len(areas) + 2 * sum(len(aims[s]) for s in area_sids) + len(SIDES) + len(recheck) and \
            text.count('!Range(SecondNearestEnemyOf(Myself),') == \
            4 * len(areas) + len(recheck) + 2 * sum(t.startswith(f'!Range({AIM2},') for s in area_sids
                                                    for a in aims[s] + fallback[s] for t in a)
        # fallback target: its aim check per band and aim (both tactic copies) beside the aimed casts' 8, its
        # roll blocks before the nearest enemy's (which reset DSA<id>), and one cast block reading DSA<id> 2
        assert text.count(f'NextTriggerObject({AIM2})') == \
            8 * len(areas) + 2 * sum(map(len, fallback.values())) + len(recheck)
        for s in area_sids:
            mark, reset = f'SetGlobal("{aim_var(s)}","LOCALS",2)', f'SetGlobal("{aim_var(s)}","LOCALS",0)'
            assert text.count(mark) == 2 * len(fallback[s]) and \
                text.rindex(mark) < text.index(reset), s
            assert text.count(f' Global("{aim_var(s)}","LOCALS",2)\n') == 1, s
        # range gate: each band's roll blocks carry its level and Range triggers, ranges past sight none
        for s in castable(game):
            bands = range_conds(s, game)
            assert all(f'HaveSpellRES("{res(s)}")\n' + ''.join(f'  {t}\n' for t in r) in text for r in bands), s
            gates = [int(t.split(',')[-1][:-1]) for r in bands for t in r if t.startswith('Range(')]
            assert all(g < VISUAL_RANGE for g in gates) and \
                (touch(s, game) or bool(gates) == (spells.ie_range(s, 1, game) < VISUAL_RANGE)), s
        assert not any(touch(s, game) and area_reach(s, game) for s in castable(game))
        if game == 'ds2':       # even with a weight, Haste must only use its dedicated friendly aim
            assert any_side_buff(30, game) and area_reach(30, game) is None and not any_side_buff(116, game)
            exe = ds2_exe_weights()
            assert weights(game).get(30, 0) == 0 and (exe is None or exe[30] == 0), 'Haste weight'
            DS2_ORDER.append(30)
            DS2_PORT_WEIGHTS[30] = 10
            try:
                assert 30 not in castable(game) and 'DSSP030' not in baf(game).replace(haste_block(), '')
            finally:
                DS2_ORDER.pop()
                del DS2_PORT_WEIGHTS[30]
        # Only the caster's step back applies on Easy and Balanced too.
        steps = [b for b in text.split('END\n') if 'DSSTPT' in b]
        assert len(steps) == 2 and all('Difficulty' not in b for b in steps)
        assert 'Range(NearestEnemyOf(Myself),15)' in steps[0]
        for b in text.split('END\n'):
            if any(v in b for v in ('DSTWND', 'DSTCST', 'DSFLED', 'DSTAIM', 'DSTATK', 'DSTINT', 'DSTHLP',
                                    'DSSHOUT', 'DSTHRD', 'DSANSWER', 'DSPOT', 'DSARC', 'DSTGRD', 'DSTWST', 'DSTSPR',
                                    'AnimState', 'Heard(', 'IsWeaponRanged')) or \
                    ('SetGlobal("DSR' in b and 'SetGlobalRandom' not in b and ',0)' not in b):
                assert HARD_UP in b or HIDEOUS in b, b
        assert text.count(f'"DSPICK","LOCALS",{castable(game)[0]})') >= 2
        # missile weapons: the slots tested are where actors.carried_items puts them (CRE word i = slottype.2da row i + 1)
        rows = [ln.split() for ln in open(os.path.join(paths.SRC, 'override', 'slottype.2da'), encoding='utf-8').read().splitlines()[3:]]
        slot = lambda w: int(rows[w + 1][0])
        assert (slot(items.LAUNCHER_WORD), slot(items.THROWN_WORD)) == (LAUNCHER_SLOT, THROWN_SLOT) and \
            tuple(map(slot, items.QUIVER_WORDS)) == QUIVER_SLOTS
        assert [b.count('EquipRanged()') for b in shots] == [1, 1, 0] and \
            'EquipMostDamagingMelee()' in shots[-1]
        # tactic 13: each wasted spell is castable; tactic 9: one gated block per healing item, the use before the flag,
        # and HEAL_ITEMS is every record items.heal_item makes usable
        assert all(s in castable(game) for s in WASTED[game]), WASTED[game]
        for r in HEAL_ITEMS[game]:
            pot = [b for b in text.split('END\n') if f'UseItem("{r}",Myself)' in b]
            assert len(pot) == 1 and HIDEOUS in pot[0] and pot[0].index('UseItem(') < pot[0].index('SetGlobal("DSPOT"'), pot
        # Hideous fruit: one give block, Hideous only, before the heal item blocks, the flag after the give
        give = [b for b in text.split('END\n') if 'CreateItem(' in b]
        assert len(give) == 1 and HIDEOUS in give[0] and FRUIT[game] in HEAL_ITEMS[game], give
        assert give[0].index('SetItemFlags(') < give[0].index('SetGlobal("DSFRUIT"') and \
            text.index('CreateItem(') < text.index('UseItem('), give
        recs = os.path.join(paths.DS2_RECORDS if game == 'ds2' else paths.RECORDS, 'item_records.json')
        if os.path.exists(recs):
            heals = {items.itm_name(r['rdff']): items.heal_item(r, game == 'ds2')
                     for r in json.load(open(recs, encoding='utf-8')) if items.heal_item(r, game == 'ds2') is not None}
            assert set(heals) == set(HEAL_ITEMS[game]), heals
            first, *leveled = HEAL_ITEMS[game]
            assert heals[first] == items.FULL_HEAL_FRUIT[game == 'ds2'], heals
            lv = [items.heal_spell(heals[r], game == 'ds2')[1] for r in leveled]
            assert lv == sorted(lv, reverse=True), lv
            # Hideous fruit: the weakest heal (Cure Light Wounds) of a fruit record
            assert lv[-1] == items.heal_spell(heals[FRUIT[game]], game == 'ds2')[1], (FRUIT[game], lv)
            print(f'  {game}: HEAL_ITEMS match the item records ({len(heals)})')
        else:
            print(f'  ({game}: no item records: HEAL_ITEMS not checked)')
        # tactic 6: with every score at weight + 1, the P blocks pick the heaviest spell (the earliest on a tie)
        w, sids = weights(game), castable(game)
        for have in ([9, 19, 28, 46, 59], [9, 19]) if game == 'ds1' else ([9, 54, 37, 29],):
            v = {s: w[s] + 1 if s in have else 0 for s in sids}
            got = [s for i, s in enumerate(sids) if v[s] > (2 if game == 'ds2' else 0) and
                   all(v[s] > v[t] for t in sids[:i]) and all(v[s] >= v[t] for t in sids[i + 1:])]
            assert got == [max(have, key=lambda s: (w[s], -sids.index(s)))], (game, have, got)
    assert 'DSSP098' not in baf('ds1') and 'SpellRES("DSSP195",NearestEnemyOf' not in baf('ds2')
    assert 'SpellRES("DSSP143",NearestEnemyOf(Myself))' in baf('ds2') and 'DSSP195' not in baf('ds1')
    assert set(DS2_ORDER) == {s for st in sets for s in st} == set(DS2_WEIGHTS), 'DS2 sets vs DS2_WEIGHTS'
    exe = ds2_exe_weights()
    if exe is None:
        print('  (no DS2 install: DS2_WEIGHTS not checked against DSUN.EXE)')
    else:
        bad = {s: (w, exe[s]) for s, w in DS2_WEIGHTS.items() if exe[s] != w}
        assert not bad, f'DS2_WEIGHTS vs DSUN.EXE: {bad}'
        print(f'  DS2_WEIGHTS match DSUN.EXE ({len(DS2_WEIGHTS)} set spells)')
    mat = ds2_exe_matrix()
    if mat is None:
        print('  (no DS2 install: FACTION_FOES not checked against DSUN.EXE)')
    else:
        from translate.core import DS2_ALLEGIANCE_EA
        for a in range(12):
            for b in range(12):
                in_exe = (a != b) and any((a in x and b in y) or (b in x and a in y) for x, y in mat)
                ea_a, ea_b = DS2_ALLEGIANCE_EA.get(a, 128), DS2_ALLEGIANCE_EA.get(b, 128)
                in_port = (ea_a == 29 and ea_b == 255) or (ea_a == 255 and ea_b == 29) or (b in FACTION_FOES.get(a, ()))
                assert in_exe == in_port, f'FACTION_FOES mismatch ({a},{b}): exe={in_exe} port={in_port}'
        print('  FACTION_FOES + DS2_ALLEGIANCE_EA match DSUN.EXE 12x12 matrix')
    if os.path.exists(creature_spells.exe_path(False)):
        import pregens
        exe_cost = pregens.psi_costs()
        assert all(exe_cost[p][0] == c for p, c in PSI_COST.items()), PSI_COST
        assert all(exe_cost[p][2:] == c for p, c in PSI_CHECK.items()), PSI_CHECK
        used = set().union(*creature_spells.PSI_SETS.values(), *creature_spells.DS2_PSI_SETS.values())
        assert used == set(PSI_COST) | {ENHANCED_STRENGTH, *DOMINATION}, used
        assert creature_spells.psi_sets() == creature_spells.PSI_SETS
        print('  PSI_COST and PSI_SETS match DS1 DSUN.EXE')
    if os.path.exists(creature_spells.exe_path(True)):
        import pregens
        rows = creature_spells.ds2_psi_sets()
        costs = pregens.psi_costs('ds2')
        for s, row in creature_spells.DS2_PSI_SETS.items():
            assert row == rows[s], (s, rows[s])
            for p in row:
                assert (PSI_COST.get(p, 0), *PSI_CHECK[p]) == (costs[p][0], *costs[p][2:]), p
    # psionic draw: each set power's share of the 10 slots equals its blocks' DSPSI values
    text = baf('ds1')
    for s, row in creature_spells.PSI_SETS.items():
        for p in set(row):
            blk = [b for b in text.split('END\n') if f'Global("DSPSET","LOCALS",{s})' in b and f'"DSPS{p}"' in b]
            vals = {int(v) for b in blk for v in __import__('re').findall(r'(?<!Set)Global\("DSPSI","LOCALS",(\d+)\)', b)}
            assert vals == {i + 2 for i, q in enumerate(row) if q == p}, (s, p, vals)
            # range test: every use and failed-check block of a targeted power carries its Range
            if psi_range(p):
                assert all(f'Range(NearestEnemyOf(Myself),{psi_range(p)})' in b for b in blk), (s, p)
        # power check: run the init script's check blocks for each slot, roll and ability score
        assert set(row) <= set(PSI_CHECK), (s, row)
        checks = psi_check_blocks(s)
        for slot, p in enumerate(row, 2):
            ab, mod = PSI_CHECK[p]
            for r in range(1, 21):
                for score in range(3, 26):
                    assert psi_check_sim(checks, slot, r, ab, score, 0) == \
                        (2 if r == 20 or (r > 1 and score + mod < r) else 1), (s, p, r, score)
            assert psi_check_sim(checks, slot, 20, ab, 25, 1) == 1 and psi_check_sim(checks, slot, 1, ab, 3, 2) == 2
    print('dscombat selftest: ok')


def main(argv):
    if argv[1:] == ['--selftest']:
        selftest()
    elif argv[1:] == ['--check']:
        if open(OUT_FLEE, encoding='utf-8').read() != flee_baf():
            sys.exit(f'{OUT_FLEE} is stale: run tools/dscombat.py')
        for game in ('ds1', 'ds2'):
            if open(out_path(game), encoding='utf-8').read() != baf(game):
                sys.exit(f'{out_path(game)} is stale: run tools/dscombat.py')
        print('DSCOMBAT.baf (DS1, DS2) is current')
    elif argv[1:] == []:
        open(OUT_FLEE, 'w', encoding='utf-8', newline='\n').write(flee_baf())
        for game in ('ds1', 'ds2'):
            os.makedirs(os.path.dirname(out_path(game)), exist_ok=True)
            open(out_path(game), 'w', encoding='utf-8', newline='\n').write(baf(game))
            print(f'wrote {out_path(game)}')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv)
