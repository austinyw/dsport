---
type: task
title: 'Arena bout: Celgor''s Dexterity 25 and AC -9'
description: 'DS''s ARENA_BOUT gives Celgor Dexterity 25 and AC -9 for the bout; the port creates him with his record stats.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/arena-bout-request.md]
touches: [tools/translate/actions.py, tools/rules.py]
tags: [translator, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T01:00:00Z
---

# Arena bout: Celgor's Dexterity 25 and AC -9

## Goal
Celgor (object 296) fights the bout with Dexterity 25 and AC -9, as REQUEST 14 sets them in DSUN.EXE, so he wins as in DS.

## Context
- [Arena bout](/tasks/arena-bout-request.md), `actions.arena_bout`.
- Our action.ids (BG2 numbering, gen_ids.py) has no `ChangeStat`. Options: an SPL applied with `ApplySpellRES` (as rules.py writes DSGLADAC for gladiators), or setting the stats in Celgor's CRE if 296 is used nowhere else.

## Done when
`arena_opening` checks Celgor's Dexterity (`CheckStat("DS296",25,DEX)`) and AC after the bout starts.

## Depends on
- [Arena bout](/tasks/arena-bout-request.md)
