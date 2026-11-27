---
type: task
title: 'The "other" object register'
description: 'Model gname[8]/[12] and special 40 ("other") so HUNT, SET_ALLEGIANCE and GETXY on it translate.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py]
tags: [translator, objects]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# The "other" object register

## Goal
Cut the remaining HUNT (262), SET_ALLEGIANCE (88) and GOXY/GETXY (54) TODOs that use the "other" object.

**Result (2026-11-26):** gname[12] (OTHER1) = SET_OTHER's object, gname[8] (OTHER) = a translated CLONE's copy, tracked in the static environment (`core.set_register`); engine calls forget gname[8]. TODOs 7,181 → 6,915 (HUNT 140 → 40, SET_ALLEGIANCE 106 → 35, SET_OTHER 346 → 34). No script mechanism needed. Left: OTHER set by the engine at runtime (GPL 124's switch, RANGE loops), CLONE at a computed cell. Scenario `other_register`. Details in [Translator internals](/translation/translator-internals.md).

## Context
SET_OTHER (op 0x41) sets the register; GETPARTY also sets it; CLONE can make the copy "other". See [Allegiance and hostility](/gameplay/allegiance-hostility.md).

## Approach
Track the register in the static environment (an object id when known); when it is only known at runtime, use a per-script global plus `ActionOverride` by script name, or a LastSeen/Nearest object where DS meant "the one just found".

## Note (2026-11-26)
The castle regions D1RG1C/1D are only entered from 1E through GPL 195 (move box at 112,13), which tests `READORDERS(gname[12])` after `SET_OTHER`: they stay unreachable until this lands (`tools/reach.py`). Update: the register resolves now; READORDERS itself is the blocker ([READORDERS conditions](/tasks/readorders-conditions.md)).

## Done when
TODO counts drop; a scenario covers one converted case.

## Depends on
- Nothing: this task can start now.
