---
type: task
title: 'Creature AI aims a gated area spell at another enemy instead of dropping it'
description: 'When the nearest enemy has one of the caster''s side within an area spell''s reach, try the second (or third) nearest enemy as the target before the spell sits out the roll, as DS searches other cells.'
status: draft
task_state: done
parent: creature-spell-area-score
verify: [creature_spell_area_fallback, creature_spell_area_aim, bout_pacing, creature_spell_pick]
priority: 8
size: M
depends_on: [/tasks/creature-spell-area-score.md]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, gemrb/baf_ds2/DSCOMBAT.baf, tests/scenarios/]
tags: [combat, creatures, spells, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Creature AI aims a gated area spell at another enemy instead of dropping it

## Goal
A monster caster whose nearest enemy is in melee with its own side still uses Fireball on an enemy standing apart, as DS's `AreaTarget` (6466:0179) finds another cell.

## Context
- Since [creature-spell-area-score](/tasks/creature-spell-area-score.md) (2026-12-10) an area spell rolls only when no other creature of the caster's side is within its reach of the nearest enemy (`dscombat.area_conds`, `NextTriggerObject`); otherwise it sits out the roll. In a melee (monsters next to the party) that means the caster's area spells are never used, while DS would aim at a cell (within 2 of the target) or, failing that, skip only that target.
- The same check works for `SecondNearestEnemyOf(Myself)` as T (`NextTriggerObject(SecondNearestEnemyOf(Myself))`, then `NearestEnemyOf(Myself)` / `SecondNearestEnemyOf(Myself)` from it). The pick would then need a per-spell target: e.g. a LOCALS `DSAIM<id>` = 1 or 2 set by the roll block and read by the cast block (`SpellRES` at `NearestEnemyOf` or `SecondNearestEnemyOf`).

## Justification
Without it, the presence rule makes monster casters in a melee fall back to Magic Missile and the like every round, weaker than DS's AI, which keeps throwing area spells at the enemies outside the melee.

## Done when
A scenario: with the nearest enemy beside one of the caster's side and a second enemy apart, the caster casts an area spell at the second enemy; `creature_spell_area_aim`, `bout_pacing` and `creature_spell_pick` still pass.

## Result
Done 2026-12-11. `tools/dscombat.py`: each area spell also runs its aim check (`area_conds(..., target=AIM2)`) and range gate (`range_conds(..., enemy=AIM2)`, plus `Detect`) at `SecondNearestEnemyOf(Myself)`; those roll blocks come first and set LOCALS `DSA<id>` 2, the nearest enemy's roll blocks follow and reset it to 0 (nearest wins). A pick with `DSA<id>` 2 is cast at the second nearest enemy (GLOBAL `DSAIM2`). Third-nearest not tried (one more target would add another block set per band; not needed for the melee case). Selftest counts updated. Scenario `creature_spell_area_fallback` (D1RG1E, DS35 beside Player1, Players 2-4 about 350 px past DS14): run 1 DSAIM2 1, DSC028 (Fireball) 1, Player2 HP 999 -> 971, DS35 alive; PASS 5/5 in 20 s.
