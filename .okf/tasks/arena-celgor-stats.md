---
type: task
title: 'Arena bout: Celgor''s Dexterity 25 and AC -9'
description: 'DS''s ARENA_BOUT gives Celgor Dexterity 25 and AC -9 for the bout; the port creates him with his record stats.'
status: draft
task_state: done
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

**Result (2026-11-28):** `arena_bout` applies `DSCELGOR.SPL` (rules.py `BOUT_CELGOR_FX`: opcode 15 DEX set 25, opcode 0 type 16 natural AC -9, permanent) to DS296 right after creating him; `arena_opening` checks DEX 25 and AC < -8. An SPL rather than his CRE, so Celgor keeps his record stats wherever else he appears. The SPL's feature blocks target the preset target (2): with target 1 (self, as the gladiator SPLs) a script's ApplySpellRES buffs its Sender, the announcer. With Celgor stronger the scenario showed it had only passed because Celgor died: its two `Kill("DS269")` hit the same corpse; now `Kill([ENEMY])` x3 and a check that both 269 die.

## Context
- [Arena bout](/tasks/arena-bout-request.md), `actions.arena_bout`.
- Our action.ids (BG2 numbering, gen_ids.py) has no `ChangeStat`. Options: an SPL applied with `ApplySpellRES` (as rules.py writes DSGLADAC for gladiators), or setting the stats in Celgor's CRE if 296 is used nowhere else.

## Done when
`arena_opening` checks Celgor's Dexterity (`CheckStat("DS296",25,DEX)`) and AC after the bout starts.

## Depends on
- [Arena bout](/tasks/arena-bout-request.md)
