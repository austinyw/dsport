---
type: task
title: 'DS1: Hold Undead holds undead only'
description: 'DSSP032 Hold Undead holds any creature: the port does not mark undead CREs. DS1 holds undead only (record flags 0x4200).'
status: draft
task_state: proposed
parent: ds1-scroll-spells-spl
priority: 5
size: S
touches: [tools/spells.py, tools/actors.py]
tags: [rules, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1: Hold Undead holds undead only

## Context
[ds1-scroll-spells-spl](/tasks/ds1-scroll-spells-spl.md) gave Hold Undead (SPIN 32) opcode 175 hold for 2+L rounds on any creature. DS1's power record has flags 0x4200 (yuan-ti `SpellRules.Default.cs` row 32), which limit it to undead; the port's CREs carry no undead mark (no `general.ids`, GENERAL byte unset), so the effect cannot be restricted yet.

## Approach
1. Find how DS1 decides "undead" (monster record race/flag; yuan-ti `SpellFlags` and the target filter for 0x4200).
2. Write it into the monster CREs (GENERAL 4 = UNDEAD, plus a `general.ids`) and give the hold opcode 175 param1 4 / param2 3 (GENERAL), or an opcode 318/324 immunity for the others.

## Done when
Hold Undead holds an undead monster and leaves a living one free (a scenario shows both).
