---
type: task
title: 'DS1 translation gap: creature fields of non-creature objects (6 sites)'
description: 'Status (.73), .86 and sex (.71.21) tests of a handler owner that is an item or info-point object: find what DSUN.EXE reads for a non-creature and fold the test.'
status: draft
task_state: proposed
parent: gap-cond-register-leftovers
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T09:00:00Z
---

# DS1 gap: creature fields of non-creature objects

**Proposed (agent, 2026-12-12)** by [gap-cond-register-leftovers](/tasks/gap-cond-register-leftovers.md): once script dialogs know their handler's owner, some of its tests became `creature field of non-creature N` (3 → 6 sites).

## Why
6 sites are assumed true or skip their body, e.g. GPL 114@0x00ea `gname[7].73 > 2` for the temple's Obj1371_0 (S124E127): GN085 is decremented as if a creature died. GPL 124@0x090c (5 info points in D1RG28) and 86@0x0084 skip their bodies.

## Context
- 114@0x00ea (S122FDE9, S122616E, S124E127: items 1254/1309, object 1371), `.73 > 2` (status down).
- 86@0x0291 / 0x0084 (`.86 != 0`), 124@0x090c and 191@0x0268 (`.86 == 0`), 57@0x0b0b (`.71.21 == 1`, sex).

## Approach
1. Read in DSUN.EXE (yuan-ti dsun-exe-reference, field reads) what a field read on a non-creature object returns (0, or an item record field at the same offset).
2. If it is a fixed value (0), fold the tests to constants in `core.field_formula`; else record why per site.
3. Scenario on the D1RG28 temple (S124E127): GN085 unchanged after "I do as I wish!" if status reads 0.

## Done when
The group shrinks (before/after from `tools/todo_summary.py ds1`), a scenario covers one site, and the suite passes.
