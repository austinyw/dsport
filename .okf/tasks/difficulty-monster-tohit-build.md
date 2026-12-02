---
type: task
title: 'Difficulty raises monster to-hit: build'
description: 'Build the option the user picks in difficulty-tohit-choice: by default a ToHitModifier SPL per hard level and a shared DSDIFF.BCS in every monster CRE that applies or removes it by DifficultyGT/LT.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/difficulty-tohit-choice.md]
touches: [tools/actors.py, tools/build_game.py, tests/scenarios/difficulty_monster_tohit.json]
tags: [rules, combat, creatures]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Difficulty raises monster to-hit: build

## Goal
Monsters hit more often at harder difficulty, as the user chose in [difficulty-tohit-choice](/tasks/difficulty-tohit-choice.md).

## Context
- [Difficulty raises monster to-hit](/ideas/difficulty-monster-tohit.md): options, source evidence, option 4.
- [Monster proficiency by class and level](/tasks/monster-proficiency-levels.md): the Balanced THAC0 offset this stacks on.
- `tools/traps.py:36` `write_spl`: an existing SPL writer to copy.

## Approach (if the recommended option is chosen)
1. Write SPLs with one opcode 54 (`ToHitModifier`) effect each, permanent until removed, values from the user's answer.
2. Write `DSDIFF.BCS`: per hard level, `DifficultyGT(n)` and a LOCALS flag unset -> `ApplySpellRES` + set flag; `DifficultyLT(n+1)` and flag set -> remove the bonus (check that 0.9.5 has `RemoveSpellRES`; else an SPL with opcode 321 removing by resource) + clear flag.
3. Put `DSDIFF` in a free script slot of every monster CRE in `tools/actors.py` (not PCs, not the narrator or sensor CREs).
4. Scenario: set `Difficulty Level`, spawn a monster, read its to-hit (or THAC0 shown in the harness actor dump) at Balanced and Hard, and after lowering it again.

## Done when
The scenario shows the monster's to-hit rises at Hard/Hideous by the chosen amount and drops back when the difficulty is lowered; all scenarios pass.

## Depends on
- [Difficulty and monster to-hit: user choice](/tasks/difficulty-tohit-choice.md)
