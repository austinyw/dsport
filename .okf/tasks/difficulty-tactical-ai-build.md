---
type: task
title: 'Difficulty: smarter enemy tactics, build'
description: 'Build the Hard/Hideous enemy tactics the user picks in difficulty-tactical-ai as Difficulty-gated DSCOMBAT blocks, with scenarios at Hard/Hideous vs Balanced.'
status: draft
task_state: in-progress
parent: difficulty-tactical-ai
priority: 5
size: L
depends_on: [/tasks/difficulty-tactical-ai.md]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, gemrb/baf_ds2/DSCOMBAT.baf, tests/scenarios/]
tags: [rules, combat, ai]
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
