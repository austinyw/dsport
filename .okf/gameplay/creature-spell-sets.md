---
type: reference
title: "Creature spell and psionic sets (DSUN.EXE)"
description: "What a DS1 creature's spell set (+0x3E) and psionic set (+0x46) list, read from DSUN.EXE, how many casts it gets, and which creatures use each set."
status: draft
tags: [creatures, spells, psionics, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
sources:
  - id: dsun-exe-reference
    resource: "file:D:/Downloads/gemrb/dsport/ref/yuan-ti/.github/instructions/dsun-exe-reference.md"
    title: "DSUN.EXE reference, character record and 'A creature's casts' (lines ~1595-1635)"
  - id: spell-catalogue-ds1
    resource: "file:D:/Downloads/gemrb/dsport/ref/opends/docs/catalogues/spell-catalogue-ds1.md"
    title: "DS1 spell catalogue (SPIN ids, levels, names)"
---

# Creature spell and psionic sets (DSUN.EXE)

A monster's character record (RDFF type 4) has `+0x3E` spell set and `+0x46` psionic set, one byte each, 0 none. `tools/vendor/ds1_parsers.py` exports them as `spell_set` / `psionic_set` in `extract/ds1/records/monsters.json`. The sets themselves live in DSUN.EXE, not in the GFFs. Found by [creature-spellcasting](/tasks/creature-spellcasting.md).

## Reading them (checked 2026-12-02 against our DSUN.EXE)
File offset = MZ header size (`e_cparhdr * 16`) + `seg * 16` + offset.
- **Spell set** *s*: `3FB9:0110 + 14*s`, 7 int16 words, value = SPIN id - 1, -1 = empty slot. Set 0 is empty.
- **Psionic set** *s* (1-9): `37F0:001C + 10*(s-1)`, 10 bytes, value + 139 = SPIN id (139-172, the psionic powers `tools/pregens.py` stubs as `DSPS<id>.SPL`). The 10 bytes are the AI's picks, with repeats as weights.

| set | spells (SPIN id, level) | creatures (classes) |
|---|---|---|
| 1 | Magic Missile 9 (1), Fireball 28 (3), Melf's Acid Arrow 19 (2), Ice Storm 46 (4), Cone of Cold 59 (5) | 11: Celgor-type "Defiler" (defiler 9), Balkazar and image, Egrus (preserver 9), Cheee-smak-tunk! |
| 2 | Cause Light Wounds 73 (1), Hold Person 87 (2), Poison 120 (4), Slay Living 137 (5), Cause Disease 98 (3) | none in DS1 |
| 3 | Cause Light Wounds 73, Hold Person 87 | 4: Druid of Waters, Rogue Shaman, Templar (4), Visionary |
| 4 | CLW 73, Hold Person 87, Dehydrate 115 (4), Cause Disease 98, Flame Strike 132 (5) | 2: Dakaren, Druid (6/10) |
| 5 | Magic Missile 9, Stinking Cloud 23 (2), Lightning Bolt 33 (3), Turn Pebble to Boulder 54 (4) | 6: Click-tunk!, Hermit, Linara, Notaku, Spider Mage, Troop Leader |
| 6 | Cause Fear 79 (1), Hold Person 87, Cause Blindness or Deafness 96 (3) | 1: Mehtar |
| 7 | set 6 + Blood Flow 109 (4) | 5: Keldar, Mikquetzl, Templars (19/8) |
| 8 | set 6 + Dehydrate 115 | 4: Father Garyn, Wind Druid, Wyvern x2 (no class) |
| 9 | id 1 (Armor) in all 7 slots; likely a placeholder | 1: Vrock (9/8) |

| psionic set | SPIN ids (AI pick list) | creatures |
|---|---|---|
| 1 | 140 165 139 147 140 139 147 140 140 147 | Dagolar |
| 2 | 142 140 170 139 161 142 170 139 165 161 | Jake, Maris, Mow, Psionicist |
| 3 | 139 142 143 144 (x2) 139 142 | Daggoran |
| 4 | 170 170 164 161 170 161 164 161 170 161 | Dagolar Slime, Skull Elder |
| 5 | 160 147 139 159 141 (x2) | Cheee-smak-tunk! |
| 6 | 161 x4, 166, 161 x5 | Blind One |
| 7 | 163 164 164 164 164 161 161 161 161 161 | First Folk, Outcast, Undermt Folk |
| 8 | 160 162 165 165 161 147 143 154 140 144 | Psurlon, Psurlon Adept |
| 9 | 161 x10 | Screamer Beetle |

## Casts (DSUN.EXE `6798:071C`, `6798:0B32`)
Counted the first time the AI asks: for spell levels 1-9 add the slots of the creature's classes, scale by current / record HP, then deal one cast at a time to the set's spells in order, round and round, while that level has slots left. Slot rows: class codes 1-8 (clerics, druids) row 3 (max 9) plus a Wisdom row (offset 6, max 3); 11, 18, 19 (preserver, defiler, templar) row 1 (max 5); 13-16 (rangers) row 2. A level 5 preserver gets 3/2/1 casts of levels 1-3. Exact row formula: the exe reference, "A creature's casts".

## Port notes
- Monster CREs are class 0 ([Character rules](/gameplay/character-rules.md)). Rather than give casters a class for slots, write the computed casts as memorised spells (one CRE memorisation entry per cast), so the DS count is used and the class stays 0.
- Spell levels above are the catalogue's (ids 1-69 wizard spells, 70-138 priest spells, by catalogue order); the SPL type follows that.
- The AI's choice weights (`SpellWeights`, 174 entries in yuan-ti `CreatureRules.cs`) are ported for the set spells (see "Casting AI"); its area target choice is not ([creature-spell-area-score](/tasks/creature-spell-area-score.md)).

## Memorised casts (tools/creature_spells.py, creature-spell-memorize, 2026-12-02)
`creature_spells.CastRules` reads the sets, the class-code bytes (`DS:0664`, 20 codes) and the slot rows (`DS:0678`) from DSUN.EXE at build time; DS:0000 is file `0x48960` (rules.py's STR carry table, DS:0740 = file 0x490a0). `actors.py` gives every monster CRE its set's DSSP SPLs as known spells, each memorised once per cast (flag 1), with one memorisation entry per type and level whose slots equal its casts. The CRE stays class 0: GemRB's CREImporter keeps the memorisation as written, and nothing in the core resets slots for a class-0 actor. `tools/creature_spells.py --selftest` checks the rows, Celgor's casts and a written CRE; scenario `creature_spell_memorize` checks them in game.
- Casts are counted at the record's hit points (the CRE loads at full HP), so the HP scale is 1 in the build; `casts(m, hp=)` has it for a later in-game recount.
- Class-code bytes: codes 1-8 rows 3 and 4 (Wisdom), 11, 18, 19 row 1, 13-16 row 2; codes 9, 10, 12 and 17 have none. So Rogue Shaman and Vrock (code 9) and the Wyverns (no class) know their set's spells but have no casts. Set 9 (Armor, id 1, x7) has no DSSP SPL and is skipped.
- A human's later classes count only while below the first's level (exe reference); no DS1 caster is affected.
- Caster level: a class-0 CRE casts at `GetXPLevel` (the CRE level bytes, `Actor::GetBaseCasterLevel` falls back to it), so Celgor's level-9 Fireball uses DSSP028's level-9 header.
- Results: Celgor-type Defiler (set 1) Magic Missile 5, Melf's Acid Arrow 4, Fireball 3, Ice Storm 2, Cone of Cold 1; Father Garyn (druid 7, set 8) Cause Fear 4, Hold Person 3, Cause Blindness 2, Dehydrate 1.

## Casting AI (gemrb/baf/DSCOMBAT.baf, creature-spell-ai, 2026-12-02)
Every converted creature's default script, `DSCOMBAT` (generated by `tools/dscombat.py`, creature-spell-weights, 2026-12-03), picks a spell once a round as DS does (yuan-ti `Battle.Ai.cs` TrySpells, `6466:00B8`): each set spell it has memorised rolls 1d`SpellWeights` (Magic Missile 40, Melf's Acid Arrow 25, Stinking Cloud 27, Fireball 63, Lightning Bolt 47, Ice Storm 59, Turn Pebble 35, Cone of Cold 55, Cause Light Wounds 10, Cause Fear 19, Hold Person 15, Cause Blindness 10, Blood Flow / Dehydrate / Poison 30, Flame Strike 51, Slay Living 60; Cause Disease has no weight, so it is never cast), touch spells only with the nearest enemy in reach (`Range(NearestEnemyOf(Myself),4)`, one DS cell), and the highest roll is cast (ties: the earlier in the script's fixed order) at the nearest enemy with `StopMoving()` + `SpellRES`; then it attacks until the next round. With Celgor's set 1 the first pick is Fireball 37%, Ice Storm 30%, Cone of Cold 25%, Magic Missile 7%, Acid Arrow 1% (`dscombat.py --selftest`). Each cast adds 1 to GLOBAL `DSC<SPIN id>` (scenario `creature_spell_pick`: two bouts cast {Cone 1, Fireball 1, Ice Storm 2, Magic Missile 2} and {Cone 1, Fireball 3, Ice Storm 2, Magic Missile 1}; `bout_pacing` 2 of 2, 43-46 s). Touch gating is not checked live yet ([creature-spell-touch-scenario](/tasks/creature-spell-touch-scenario.md)). Not ported: DS's area scoring (the cell within 2 of the target with the most enemy HP less friendly HP; [creature-spell-area-score](/tasks/creature-spell-area-score.md)), stepping back before a cast, and each spell's range (SpellRES walks into it). Until 2026-12-03 the script cast in a fixed order (Slay Living, Flame Strike, Cone of Cold, Poison, Fireball, ...) as soon as it could, every round.
- **How the script rolls** (all in one script pass): block R (LOCALS timer `DSCASTRD` 6 s expired, any set spell memorised via `ForceMarkedSpell(1)` + `OR(n) HaveSpellRES`, since GemRB's `HaveAnySpells` is always false ([upstream-haveanyspells](/tasks/upstream-haveanyspells.md)), an enemy in sight) zeroes the scratch rolls `DSR<id>` (GLOBAL: `GlobalsGT`/`GlobalsLT` read GLOBAL only; one pass runs alone, so creatures cannot mix them), sets LOCALS `DSROLL` and `Continue()`s; one block per spell rolls `SetGlobalRandom("DSR<id>","GLOBAL",1,w,1)` (the dice form: third int = Roll(1, w, 1); the plain form uses `RandomNumValue`, one value per script pass, so the rolls would move together; `gen_ids.py` gives action 403 the extra `I:Plus*`); one block per spell picks the winner by `GlobalsGT`/`!GlobalsLT` against all others into LOCALS `DSPICK`; a last block clears `DSROLL` without `Continue()`, so the cast block starts on the next pass as GemRB's running block (`lastResponseBlock`; a block reached through `Continue()` never becomes it, and the next pass would `Stop()` its own cast). The chain only works if its actions run at once: `gemrb/override/instant.ids` (the demo's list plus `StartTimer`, `SetGlobalTimer`, `SetGlobalRandom`) makes them instant (GemRB `Scriptable::AddAction` runs an instant action at once when the queue is empty; R's `Stop()` empties it). A cast still running when the next round's roll comes (walk + casting time over 6 s) is interrupted.
- **HaveSpellRES needs a marked spell** (stock GemRB 0.9.5 `GameScript::HaveSpell`): with int0 0 and the sender's `LastMarkedSpell` 0 it returns false before it looks at the resref, so a bare `HaveSpellRES` is never true. `ForceMarkedSpell(1)` (an IWD2 trigger GemRB binds by name, always true; `trigger.ids` 0x40E7, `tools/gen_ids.py`) sets it first. Nothing else reads LastMarkedSpell for a `...RES` action. Upstream fix: [upstream-havespellres-marked](/tasks/upstream-havespellres-marked.md).
- **SpellRES in the arena bout** (spellres-bout-stuck, 2026-12-03): on 2026-12-02 Celgor's scripted `SpellRES` ran 401 ticks in 40 s with no cast and nothing spent, and so did a harness `ActionOverride("DS296",SpellRES("DSSP009",Player1))` during the bout, while the same ActionOverride cast at once outside it and `ForceSpellRES` cast in the bout (stats clean; `SF_NO_LOS` did not help). That stall no longer reproduces: with the current build (after spell-area-projectiles changed the SPLs) a plain `SpellRES` DSCOMBAT cast 6-7 spells in 3 of 3 bout runs (Celgor won 2, lost 1 to dice). Not re-proven which change cured it.
  - The one SpellCore wait that can last forever (GemRB `GSUtils.cpp SpellCore`, SC_RANGE_CHECK, so `SpellRES` but not `ForceSpellRES`): once in range it returns without casting while `act->InMove()`, i.e. while the actor still has a walk path. `ClearActions` (an `ActionOverride`, a new script response) does not clear the path, and a path blocked in a crowd keeps getting re-planned (`Map.cpp` NewPath near other actors, `Movable::Backoff`) instead of ending, so a leftover walk (an `Attack` approach, the arena entry) can hold the cast for the whole bout. The other early returns release the action (no target, cannot walk nearer, unseen target) or end by themselves (aura cooldown, one round). So DSCOMBAT runs `StopMoving()` (GemRB action, `action.ids` 407, `tools/gen_ids.py`) before each `SpellRES`.
  - With `StopMoving` + `SpellRES`: `bout_pacing` 4 of 4 passed (6-7 spell hits, Celgor wins), `harness --all` 122/122. SpellRES walks into range, can be disrupted, and spends the memorised copy itself.
- `ForceSpellRES` (flags SC_SETLEVEL | SC_NOINTERRUPT, used until 2026-12-03): casting level 0 = the caster's own, no disruption by damage (DS1 has no casting window: a cast is the caster's turn; DSUN.EXE only keeps a member hit this round from starting one), no range check, and it spends nothing (hence `RemoveSpellRES` then). Back to it if disruption starts losing bouts.
- With `SpellRES` the casting time (= spell level in `tools/spells.py`) matters: GemRB disrupts a cast on any damage taken during it (no `SIMPLE_DISRUPTION`); in the 2026-12-03 runs the area spells usually kill the sligs before they reach Celgor.
- Result: in `bout_pacing` Celgor opens with Cone of Cold (35), then Fireball x3 and Ice Storm x2, and wins in 28-31 s (4 of 4 runs), as in DS; before, he died in 18-66 s.

## Spell files (tools/spells.py, creature-spell-spl, 2026-12-02)
The build writes `DSSP<SPIN id:03>.SPL` (wizard type 1, priest type 2, catalogue level) for the 18 spells above; `tools/spells.py --selftest` checks them. Port choices:
- Level-scaled spells (Magic Missile, Fireball, Lightning Bolt, Cone of Cold, Cause Fear, Hold Person, Dehydrate) get one extended header per caster level 1-9; the rest one header.
- Damage uses opcode 12 with dice; the DS element mask (catalogue `fx`, bits in the exe reference "Elements") picks the IE damage type: fire, cold, acid, electricity, bludgeoning -> crushing, else magic.
- A damaging spell with a save is save-for-half: feature block special word 2 = 1, which GemRB reads as `IsSaveForHalfDamage` (EFFImporter v1). A condition spell's save negates it. Saves: "spells" -> spell, "poison" -> death.
- Conditions: Cause Fear panic (24), Hold Person hold (175, any creature), Cause Blindness blind (74, until cured), Cause Disease disease (78 mode 3: 1 HP per 10 s, until cured), Stinking Cloud helpless sleep (39, damage does not wake) 4 rounds, Blood Flow paralyse (109) 3 rounds (its own-side 2d6 heal is not ported), Poison 1000 damage after 10 rounds (timing 4, DS Poisoned), Slay Living 4d8 plus 1000 on a failed save vs death (DSUN "without a save").
- Melf's Acid Arrow does its 2d4 once (the DS Acid condition is not ported).
- Area spells (spell-area-projectiles, 2026-12-03): Stinking Cloud, Fireball, Ice Storm, Flame Strike (burst), Lightning Bolt (line), Cone of Cold (cone) target a point (extended header target 4, count 0) and carry a PRO V1.0 area projectile `DSP<B|L|C><DS area:03>` (e.g. `DSPB080`), listed in `projectl.ids` from value 1 up (0 stays GemRB's default projectile, which also delivers the payload to each target); the header's projectile field is the ids value + 1 (`SPLImporter` decrements it). A burst explodes at the target at once: speed 0 (`Projectile::NextTarget` then puts it on the target point; GemRB's `PEF_NO_TRAVEL` is the opposite, it sets the destination to the caster, so a first try blew Fireball up on the caster); a line hits everyone from caster to target (`PEF_LINE`, so its length is the cast distance, not the DS 40); a cone spreads from the caster (`PAF_CONE`, 90 degrees, never the caster itself), one PRO per caster level for Cone of Cold's 40/level. The area flags are 0, so everyone in sight is hit, friend or foe, except the caster: every area PRO sets `PSF_IGNORE_CENTER` (sparking flag 16, which `SecondaryTarget` reads as "skip the caster"). Without it, Celgor's Fireball at the sligs in melee killed him within 17 s and `bout_pacing` failed (DS: Celgor wins). Whether DS1 spares the caster is not checked ([spell-area-size-check](/tasks/spell-area-size-check.md)). Size: GemRB's explosion radius is in pixels (`SecondaryTarget` searches `ExplosionRadius / 16` "feet", `Feet2Pixels` back); the catalogue area is read as a diameter in DS pixels at 3 port px each (a DS cell is 48 px here), so radius = area * 3 / 2: Fireball 120 px. Not checked against DS1 ([spell-area-size-check](/tasks/spell-area-size-check.md)). Scenario `spell_area_fireball`.
- Line and cone (spell-area-line-cone-scenarios, 2026-12-03): a `PEF_LINE` projectile needs a travel BAM: GemRB's `Projectile::DrawLine` blits `travelAnim[face].NextFrame()` at every path node with no null check, so the first Lightning Bolt crashed GemRB (access violation, right after loading `dspl040.pro`; the log only shows "Frame fetched while animation is inactive"). The line PROs now name `DSBOLT` (BAMRes1, 0x104), a 3-frame 12x12 blue-white spark `spells.bolt_bam()` writes, drawn every 20 px (speed 20 = the path stepping). Cones need none (`PAF_CONE` sets `PEF_NO_TRAVEL`), bursts neither (speed 0). The line also explodes at its end with the PRO's explosion radius (60 px for DSPL040), so an actor within that of the target point can be hit twice (line + `SecondaryTarget`); not checked against DS1. Scenario `spell_area_line_cone`: Lightning Bolt hits the two PCs on the line and not one 100 px off it; Cone of Cold (caster level 2, 120 px, 90 degrees) hits the PC 80 px in front of the caster and not the ones 80 px behind or 110 px beside.
- Range: DS range / 8 (at least 5), touch (-2) 1, 0 -> 30. The DS unit is not checked against GemRB's; these are guesses ([spell-area-size-check](/tasks/spell-area-size-check.md)).
- Names are the catalogue's (SPIN) names; descriptions are a placeholder line ("Wizard spell, level 3.").
