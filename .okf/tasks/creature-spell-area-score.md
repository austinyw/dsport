---
type: task
title: 'Creature AI aims area spells where they catch the most enemy HP'
description: 'Port DS AreaTarget (6466:0179) for creature casters: score cells near the target by enemy HP less friendly HP, skip a spell with nowhere worth it, step back before casting.'
status: draft
task_state: done
verify: [creature_spell_area_aim, bout_pacing, creature_spell_pick]
priority: 7
size: M
depends_on: [/tasks/creature-spell-weights.md, /tasks/ship-merged-upstream-fixes-1206.md]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tests/scenarios/]
tags: [combat, creatures, spells, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Creature AI aims area spells where they catch the most enemy HP

## Goal
Creature casters place area spells as DS does, not always on the nearest enemy.

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Casting AI": since creature-spell-weights (2026-12-03) `tools/dscombat.py` writes DSCOMBAT, which picks by `SpellWeights` (rolls in one script pass) and casts every spell with `SpellRES` at `NearestEnemyOf(Myself)`.
- DS (yuan-ti `Battle.Ai.cs` `AreaTarget`, DSUN.EXE `6466:0179`): self and helpful touch spells on itself; otherwise, of the cells within 2 of the target in sight and range, the one whose area holds the most hit points of the other side; a monster scores enemy HP less its own side's, a party-side caster only cells with no allies and enemy HP above |weight| / 2 (32 for non-members). No such cell: the spell is skipped in the roll (and with none left the caster drops its target). Also `TrySpells`: a caster within `StepBackRange` of its target first steps back.
- Each spell's range is not gated either (SpellRES walks into it); DS only rolls spells whose cell is in range.
- Native first: a GemRB area check may need a new trigger (e.g. counting enemies near a point); check what IE/GemRB triggers can express (`NumCreatureGT` around a target, `Range`) before an engine change.

## Done when
A scenario shows a monster caster not casting an area spell where it would mostly hit its own side, and `bout_pacing` / `creature_spell_pick` still pass. Also count Celgor's wins in `bout_pacing` (about 2 in 3 before: [bout-pacing-celgor-dies](/tasks/bout-pacing-celgor-dies.md)) and say whether DS's aim changes that; the scenario accepts either winner.

## Findings (2026-12-06, worker; nothing built or changed in the game yet)
- **Stock 0.9.5 BAF cannot test "a creature of the caster's side near the target".** Every distance trigger measures from the script's own actor (the Sender): `Range`, `NearLocation` (a fixed point, or the Sender's own position), and `NearSavedLocation`. Its EE object form (`NearSavedLocation(O,S,I)`, IESDP 0x40E4: "the object is near ... a point marked by a variable") still measures the Sender in GemRB (`WithinRange(Sender, p, ...)`, master `core/GameScript/Triggers.cpp:1684`), so `SaveObjectLocation` + `NearSavedLocation` does not help either. The counting triggers (`NumCreatures*`, `NumCreatureVsParty*`) count the whole area (`Matching.cpp:470`, `GetAllObjects` over the map), not around a point. `InLine` takes its second creature by script name only. There is no `TriggerOverride` (EE-only; WeiDU compiles it to `NextTriggerObject`).
- **What unblocks it: `NextTriggerObject` as the EE has it**, our upstream PR [#2616](https://github.com/gemrb/gemrb/pull/2616) ([upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md)), **merged 2026-12-06** (`gh pr view 2616`: MERGED 14:39Z). It is not on the `ship` branch yet (`git log ship --grep NextTriggerObject` shows only the 2005-era commits), so `ship-install` still has the old behaviour, which only moves the object into the next trigger's object parameter. Cherry-picking it is [ship-next-trigger-object](/tasks/ship-next-trigger-object.md) (proposed). It also means the port's minimum GemRB becomes the first release with #2616.
- **Planned check once that is in** (for each area spell, at the nearest enemy T): `NextTriggerObject(NearestEnemyOf(Myself))` followed by `Range(NearestEnemyOf(Myself),r)` is evaluated by T, so it reads "the creature of the caster's side nearest to T is within r of T". `Range(SecondNearestEnemyOf(Myself),r)` reads the same for the second nearest. Skip the spell if the second nearest is within r, or if the nearest is within r while the caster itself is not within r of T (the caster is spared by `PSF_IGNORE_CENTER`). r comes from the spell's PRO (burst radius; a line or cone needs its own bound). A fallback target, the second nearest enemy, would stand in for DS's search of the cells within 2 of the target.
- Not expressible even then: DS's HP sums (enemy HP less friendly HP over the area) and the 5x5 cell search. The port would compare presence, not HP. Also open, and doable natively now: each spell's range gate (`Range(NearestEnemyOf(Myself),n)` in the roll block) and stepping back before a cast. Both are filed as [creature-spell-range-stepback](/tasks/creature-spell-range-stepback.md) (proposed).

## Answers (user, 2026-12-06)
1. **Yes:** the port's minimum GemRB is the first release with #2616. This task waits only on [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md) putting #2616 on `ship`.
2. **Yes:** the port rule is presence, not DS's HP score: skip an area spell when another creature of the caster's side is in its area. No engine trigger for HP sums, no new upstream PR.

## Open questions (answered above)
1. (Cherry-picking #2616 onto `ship` is now part of [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md), open; `ship-next-trigger-object` was rejected as a duplicate, 2026-12-06.) Accept the first GemRB release with #2616 as the port's minimum? This task waits on it.
2. Is "skip an area spell when any other creature of the caster's side is in its area" (a presence check, not DS's HP score) acceptable as the port rule? The alternative is an engine trigger that sums HP around a point, which would mean a new upstream PR.

## Result (2026-12-10)
- `tools/dscombat.py` (`area_reach` / `area_conds` / `CONE_AIM`): each area spell's roll block runs only with no other creature of the caster's side within the spell's reach of the nearest enemy T, tested from T with `NextTriggerObject(T)` (trigger.ids `0x40E0`, `tools/gen_ids.py`). Reaches: Fireball / Ice Storm / Cone of Cold 15, Lightning Bolt 16, Stinking Cloud 8, Flame Strike 4. DS1 and DS2 DSCOMBAT regenerated; `dscombat.py --selftest` ok.
- Scenario `creature_spell_area_aim`: 7/7 PASS; `harness.py --prove` OK (main's game FAIL 3/7). `creature_spell_pick` PASS.
- Celgor in `bout_pacing`: won 15 of 15 runs (9 at -j4, 6 at -j1, `DSHARNESS bout winner` step), against about 2 in 3 on 2026-12-03. The aim cannot be the cause: he has no ally in the bout, so no area spell is gated; the change comes from the spell work merged since (creature-spell-weights, spell-area-projectiles). Label updated.
- One of the 9 parallel runs failed "no rampager hit above 24": `harness.parse_combat` added Celgor's 28-point Fireball to a rampager `Performattack` line that had no roll yet. Fixed: damage joins an attack only after its result line (rerun of that log: no rampager damage entries; the 28 is now unattributed).

## Verifier fix (2026-12-11)
- Cause of the party deaths: not IE_MINHITPOINTS failing but the DS death band (`DSDeathBand.py`, task death-unconscious-band): a PC at the 1 HP floor hit for HP + 10 or more is killed with `Death`. Navo at 11 HP took a hit that the floor clamped to 1, and DSDEATH read the full damage.
- Fix: the scenario now sets every PC's base max HP and HP to 999 (two `py` steps) and asserts `HPGT(Player1,500)` before the creatures appear, so no hit reaches the band.
- Evidence: alone 8/8 PASS (`build/h1.log`); 5 runs of `harness.py --all -j4 --retry 0 creature_spell_area_aim bout_pacing creature_spell_pick death_unconscious_band`: 4/4 passed every time (`build/par1..5.log`).

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: Make `creature_spell_area_aim` reliable under the parallel gate (`harness.py --all -j4`). In 3 of 4 such runs a party member died even though the scenario sets IE_MINHITPOINTS 1 on every PC. The Animated Statue DS35 took Navo from 11 to 1 HP and the next hit still killed them. The party then died, the game ended, the DS35 removal never took effect, and "DS35 is removed" and "Fireball rolls again" both failed. Keep the party alive for the whole run, for example by checking that the minimum-HP guard actually applies before DS35 turns hostile, or by using a non-damaging or weaker creature of the caster's side. Then rerun it several times at `-j4` and show it passes every time.

- check-done-when: fail - `bout_pacing` and `creature_spell_pick` passed in all 4 of my multi-scenario runs and `creature_spell_area_aim` passed 3/3 run alone, but it failed 3 of 4 times alongside other scenarios (`harness.py --all -j3`/`-j4`, e.g. `build/verify_par1.log`, `verify_par3.log`: "FAIL expects 5/7"), so the "Done when" scenario does not hold reliably.
- check-scenarios: fail - the gate is exercised by the real DSCOMBAT script (its rolls zero the planted 99s, so the expects don't just read back values the scenario set), but its guard against party death doesn't hold: each failing report shows "death Navo" or "death Kitik" and then the death movie, after which `ActionOverride("DS35",DestroySelf())` does nothing and the Fireball re-roll `until` times out.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds a print-the-winner `py` step and rewrites one label in `bout_pacing.json`; no expect, wait or timeout was removed or loosened.
- check-todo-delta: n/a - this changes the generated DSCOMBAT AI and an `.ids` file, not the `ds1_*`/`ds2_*` script translation.
- check-followups: pass - the only new task, `creature-spell-area-fallback-target.md`, adds aiming a gated area spell at the second-nearest enemy instead, which is not in this task's "Done when".
