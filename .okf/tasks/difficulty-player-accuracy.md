---
type: task
title: 'Difficulty: party hit and spell accuracy per level'
description: 'Give the party a to-hit bonus on Easy and a small malus on Hard and Hideous, and make enemy saves against party spells easier or harder to match.'
status: draft
task_state: done
verify: [difficulty_player_accuracy, difficulty_monster_tohit, difficulty_enemy_hp]
parent: difficulty-settings
priority: 6
size: M
depends_on: [/tasks/difficulty-settings.md]
touches: [tools/difficulty.py, gemrb/override/difflvls.2da, tests/scenarios/]
tags: [rules, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:00:00Z
---

# Difficulty: party hit and spell accuracy per level

Split out of [difficulty-settings](/tasks/difficulty-settings.md) (2026-12-10). The level is picked in the Esc menu's Options view (`DSOptions.DIFFICULTIES`: Easy = slider 1, Balanced 2, Hard 3, Hideous 4); monster to-hit and enemy damage per level already come from `tools/difficulty.py`.

## Why
The umbrella goal: on Easy players hit (weapons and spells) more often; on Hard a slight malus. Today `DSDIFF` drops its bonus on party members, and the `SAVES` row of `difflvls.2da` is GemRB's own (0/-4/-2/0/0/0).

## Do
- Check what the `SAVES` row does in GemRB 0.9.5 (whom it applies to) before choosing a mechanism ([GemRB reference](/reference/gemrb-reference.md)).
- Weapons: a party to-hit effect per level (opcode 54, timing 9, removable by `DSDIF0`).
- Spells: enemy save bonus/malus against party spells by level, by the native row if it fits.
- Values from the user (e.g. Easy +1, Hard -1, Hideous -1).

## Done when
A party member's to-hit and an enemy's save change with the level; a scenario covers Easy and Hard.

Result (2026-12-11): party to-hit and enemy saves follow the level. Scenario `difficulty_player_accuracy` (PASS) reads Player1's ToHit Generic and Chaero's five save stats: Balanced 0 / (13,15,14,16,16); Easy (sliders 0 and 1) +1 / (14,16,15,17,17); Hard and Hideous -1 / (12,14,13,15,15); back to Balanced 0 / (13,15,14,16,16). `difficulty_monster_tohit` and `difficulty_enemy_hp` still pass. The 70 `[GUIScript/ERROR]: Runtime Error:` lines in these runs are there with DSDiffParty disabled too, so they come from something else.

## Findings (2026-12-11)
- GemRB 0.9.5's `SAVES` row (`difficultySaveMod`) is added in `Actor::GetSavingThrow` only on the 3rd-edition path (`core/Scriptable/Actor.cpp:3318`, after the `if (!third)` early return), and only to non-PCs. darksun is 2e, so the row never applies: no native mechanism fits.
- Enemy saves: the DSDIFE/H/X SPLs gain opcodes 33-37 (timing 9) with the level's enemy save bonus (`LEVELS` 6th column; 2e `HandleBonus` lowers the save stat for a bonus). They apply to every non-party creature, so they also change saves against an enemy's own spells (rare: monsters seldom target each other).
- Party to-hit: not a script (a PC script response cancels the player's order, `tools/rearattack.py`); the GUIScript timer `DSDiffParty.py` applies a ToHitModifier (source `DSDIFP`, timing 9) from the new `difflvls.2da` row `DSPARTY` (`LEVELS` 5th column). DSDIFF's non-party blocks apply `DSDIFQ` (removes `DSDIFP`) so an NPC who leaves the party drops it.
- Values: the task's examples (party +1/+1/0/-1/-1, enemy save -1/-1/0/+1/+1), the user has not given their own; follow-up `difficulty-accuracy-user-values`.
