---
type: task
title: 'The "other" object register'
description: 'Model gname[8]/[12] and special 40 ("other") so HUNT, SET_ALLEGIANCE and GETXY on it translate.'
status: draft
task_state: open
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

## Context
SET_OTHER (op 0x41) sets the register; GETPARTY also sets it; CLONE can make the copy "other". See [Allegiance and hostility](/gameplay/allegiance-hostility.md).

## Approach
Track the register in the static environment (an object id when known); when it is only known at runtime, use a per-script global plus `ActionOverride` by script name, or a LastSeen/Nearest object where DS meant "the one just found".

## Note (2026-11-26)
The castle regions D1RG1C/1D are only entered from 1E through GPL 195 (move box at 112,13), which tests `READORDERS(gname[12])` after `SET_OTHER`: they stay unreachable until this lands (`tools/reach.py`).

## Done when
TODO counts drop; a scenario covers one converted case.

## Depends on
- Nothing: this task can start now.
