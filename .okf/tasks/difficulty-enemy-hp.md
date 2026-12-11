---
type: task
title: 'Difficulty: enemy HP per level'
description: 'Scale non-party creatures'' maximum HP by difficulty: slightly lower on Easy, slightly higher on Hard, higher again on Hideous.'
status: draft
task_state: done
parent: difficulty-settings
priority: 6
size: M
depends_on: [/tasks/difficulty-settings.md]
touches: [tools/difficulty.py, tests/scenarios/]
tags: [rules, combat]
verify: [difficulty_enemy_hp, difficulty_monster_tohit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:00:00Z
---

# Difficulty: enemy HP per level

Split out of [difficulty-settings](/tasks/difficulty-settings.md) (2026-12-10). The level is picked in the Esc menu's Options view (`DSOptions.DIFFICULTIES`: Easy = slider 1, Balanced 2, Hard 3, Hideous 4); monster to-hit and enemy damage per level already come from `tools/difficulty.py` (`DSDIFF` script, `difflvls.2da`).

## Why
The umbrella goal: Easy slightly lower enemy HP, Hard slightly higher, Hideous a further bonus. GemRB's `difflvls.2da` has no HP row (rows XP, LUCK, SAVES, DMG: [options research](/tasks/difficulty-tohit-options.md)).

## Do
- Extend `tools/difficulty.py`: per-level HP % in `LEVELS` (values from the user; propose e.g. -10/0/+10/+25 %) and an HP effect (opcode 18 Max HP, percent mode, timing 9) in the per-level SPLs that `DSDIFF` already applies and `DSDIF0` removes, so a change mid-game swaps it. Current HP must follow without healing a hurt monster to full.
- Scenario: one monster's max HP at each of the four levels.

## Done when
A monster's max HP matches the table at each level and changes when the level changes.

## Result
Result (2026-12-11): `tools/difficulty.py` `LEVELS` gains an enemy max HP column, -10/-10/0/+10/+25 % (the task's proposal: no user values were on record; [difficulty-enemy-hp-values](/tasks/difficulty-enemy-hp-values.md) asks the user). DSDIFE/H/X now also carry opcode 18 mode 2 (percent) timing 9 (Parameter1 = 100 + %), removed by DSDIF0 with the to-hit effect. GemRB scales current HP by the same percent only on the first application (`fx_maximum_hp_modifier`; EFFImporter does not load FirstApply, so a reload does not scale again), and the removal's clamp brings current HP down with max. Scenario `difficulty_enemy_hp` (Chaero DS41, base 30): 30 Balanced, 33 Hard, 37 Hideous, 27 Easy at slider 0 and 1, back to 30; hurt to 15 then Balanced -> Hard gives 16/33, not healed. `--prove`: main FAIL 3/7, this build PASS 7/7; `difficulty_monster_tohit` still PASS. Monster current HP is hidden from `GetPlayerStat` ('?', MC_HIDE_HP), so the scenario reads it with the `HP` trigger.
