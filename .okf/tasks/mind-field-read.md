---
type: task
title: 'Read the DS mind (field 75) in conditions'
description: 'GPL 42 tests COMPARE(obj_special(0x27).75) for 9 / 1 (Militza or Akar) after setting it; the test is untranslatable. Mirror the mind in a variable.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/setrecord-disposition.md]
touches: [tools/translate/actions.py, tools/translate/core.py, tools/translate/driver.py, tests/scenarios/mind_field_read.json]
tags: [actions, ai, conditions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Read the DS mind (field 75) in conditions

## Goal
GPL 42's `COMPARE(obj_special(0x27).75)` (IFCOMPARE 9 → "Militza", 1 → "Akar", else pick by gflag[206] and store 9 or 1) translates, so the dialog shows the name it picked.

Result (2026-12-03): field-75 writes also store mind + 1 (LOCALS DSMIND on Myself, GLOBAL MD<oid> on a named object); reads test it, falling back to the record mind (monsters.json) of the dialog's speakers. GPL 42@0x0040 TODO gone; scenario mind_field_read (Akar unset, Militza stored, both ORELSE branches).

## Context
- [Allegiance and hostility](/gameplay/allegiance-hostility.md) "Mind": writes map to `ForceAIScript`; nothing records the value, so a read is untranslatable (`condition: field comparison ... assumed true`, GPL 42@0x0040).
- It is the only read of field 75 in DS1 (`grep '\.75' extract/ds1/gpl/*.gpl`).
- Approach: alongside `ForceAIScript`, `mind_actions` could set a GLOBAL `MD<oid>` for a known object id; the read tests it (unset = the record's mind, from `monsters.json`). Field 75 of `obj_special(0x27)` (the target) in GPL 42 needs the object id resolved: check which object GPL 42 runs for.

## Done when
GPL 42's TODO is gone and a scenario (or the dialog report) shows the name chosen by the stored value.
