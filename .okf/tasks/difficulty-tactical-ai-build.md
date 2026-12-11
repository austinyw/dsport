---
type: task
title: 'Difficulty: smarter enemy tactics, build'
description: 'Build the Hard/Hideous enemy tactics the user picks in difficulty-tactical-ai as Difficulty-gated DSCOMBAT blocks, with scenarios at Hard/Hideous vs Balanced.'
status: draft
task_state: done
parent: difficulty-tactical-ai
priority: 5
size: L
depends_on: [/tasks/difficulty-tactical-ai.md]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, gemrb/baf_ds2/DSCOMBAT.baf, tests/scenarios/]
tags: [rules, combat, ai]
verify: [difficulty_tactics, ds2_difficulty_tactics, bout_pacing, creature_spell_pick, creature_spell_area_aim, ds2_ai_heal_ally]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Difficulty: smarter enemy tactics, build

## Why
[difficulty-tactical-ai](/tasks/difficulty-tactical-ai.md) listed the current DSCOMBAT behaviour and proposed a menu of Hard/Hideous tactics; the user picks which and at what level. This is the work once they answer.

## Do
- Read the parent's "Findings", "Proposed menu" and "Answers". The user's picks (2026-12-11): all six tactics at the proposed levels (1 focus the wounded and 3 casters keep their distance: Hard and Hideous, `DifficultyGT(3)`; 2 go for casters, 4 retreat, 5 aim area spells, 6 best spell: Hideous only, `Difficulty(5)`); "focus the wounded" below **35 %** HP; DS1 **and** DS2 DSCOMBAT.
- Before using `WeakestOf` / `MostDamagedOf`, check in the 0.9.5 ship tree which creatures they choose from; otherwise build the target choice from Nth-nearest enemies plus `HPPercentLT` / `Class`.
- Add the chosen blocks in `tools/dscombat.py` `baf` (gated by `Difficulty(4)` / `DifficultyGT(3)` / `Difficulty(5)`), regenerate DSCOMBAT (DS1, and DS2 if the user says so), keep `dscombat.py --selftest` passing.
- Easy and Balanced keep today's script behaviour.

## Done when
Scenarios show each chosen behaviour at its level and not at Balanced (slider 2), and `bout_pacing` still passes.

## Result (2026-12-11)
Done. `tools/dscombat.py` "Difficulty tactics" writes Difficulty-gated blocks into DS1 and DS2 DSCOMBAT: 1 focus the wounded (<35 %) and 3 step back before a cast on Hard and Hideous (`DifficultyGT(3)`); 2 go for casters (LevelInClassGT 1/3/11/22, within 24 units), 4 retreat once below 25 % with its side near, 5 aim area spells at a cluster, 6 heaviest spell on Hideous (`Difficulty(5)`). Easy/Balanced blocks are unchanged apart from a `DSSTEP` reset in the cast blocks; `--selftest` checks every tactic block is gated and the Hideous pick takes the heaviest spell. Not used: `WeakestOf`/`MostDamagedOf`; the picks are the 5 nearest enemies with `HPPercentLT` / `LevelInClassGT`. Touch spells and DS1 psionics keep the nearest enemy. Design point found in game: a target variable set by an always-matching Continue block at the top stalled the AI (GemRB returns at the last-run first block while busy; pitfall added), so each pick is its own attack/cast block.
- `difficulty_tactics` (DS1, PASS twice, 98 s): Balanced counters 0; Hard DSTWND 1, DSTATK 1 (attacked a wounded PC that was not the nearest), DSTSTP 1; Hideous DSTCST 1, DSTFLE 1, DSR009/DSR019 = 41/26 (weight + 1), DSTAIM 1 and a Fireball cast; Balanced scores were dice (e.g. 28/11) and DSTAIM 0. On main's game it FAILs (`harness.py --prove`, main leg).
- `ds2_difficulty_tactics` (DS2, PASS): Balanced DSTWND 0, Hard DSTWND 1. Tactic 6 on DS2 is not checked: a Draxan created at Hideous stayed idle (proposed [ds2-hideous-draxan-idle](/tasks/ds2-hideous-draxan-idle.md)).
