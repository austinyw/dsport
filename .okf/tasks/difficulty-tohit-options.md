---
type: task
title: 'Difficulty and monster to-hit: options'
description: 'Find how harder difficulty settings can make monsters hit more often in GemRB 0.9.5 (difflvls.2da luck and damage, or a difficulty-gated script effect), with source evidence, and put the choice to the user.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [.okf/ideas/difficulty-monster-tohit.md, .okf/tasks/difficulty-settings.md]
tags: [rules, combat, research]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T10:00:00Z
sources:
  - id: idea
    resource: /ideas/difficulty-monster-tohit.md
    title: 'Difficulty raises monster to-hit'
---

# Difficulty and monster to-hit: options

Research for [Difficulty raises monster to-hit](/ideas/difficulty-monster-tohit.md): at normal difficulty monsters hit as often as in DS1; harder settings should make them hit more often.

Result (2026-12-01): no native route. `difflvls.2da` has DMG/XP/LUCK/SAVES rows only; LUCK reaches only player-class actors (our monsters are class 0) and the enemy attack roll ignores the target's luck, so party luck cannot make enemies hit more. Recommended: a difficulty-gated opcode 54 SPL applied by a shared monster script (+2 Hard, +4 Hideous). Evidence and options are in the idea; the question is [difficulty-tohit-choice](/tasks/difficulty-tohit-choice.md) (needs-user), the build [difficulty-monster-tohit-build](/tasks/difficulty-monster-tohit-build.md).

## Questions
1. In `D:\Downloads\gemrb\gemrb-wt\ship` (0.9.5), how does difficulty enter combat? Read `GameData::GetDifficultyMod` and its callers in `Actor.cpp`: which difflvls.2da columns exist, and does party luck change enemies' attack rolls at all? Cite file:line.
2. Native route: can a difflvls.2da setup, for example negative party luck at hard difficulty, make enemies hit more? If so, by how much per level.
3. Script route: a difficulty-gated to-hit bonus on monsters (`DifficultyGT` trigger plus an effect or a baked CRE THAC0 change). What would it cost in the translator or the build, and does it interact with [Monster proficiency by class and level](/tasks/monster-proficiency-levels.md)?
4. What BG2 does at each difficulty, for the [rules direction](/decisions/ds-vs-gemrb.md).

## Done when
The idea concept holds the options with evidence and a recommendation, and its question to the user is written down. This task is then done, and the idea moves to "Needs the user". The build task is written once the user picks an option.

## Depends on
- Nothing: this task can start now.
