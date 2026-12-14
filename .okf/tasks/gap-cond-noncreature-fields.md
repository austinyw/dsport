---
type: task
title: 'DS1 translation gap: creature fields of non-creature objects (6 sites)'
description: 'Status (.73), .86 and sex (.71.21) tests of a handler owner that is an item or info-point object: find what DSUN.EXE reads for a non-creature and fold the test.'
status: draft
task_state: done
parent: gap-cond-register-leftovers
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py, tests/scenarios/noncreature_field_status.json]
verify: [noncreature_field_status]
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

**Result (2026-12-14):** Folded `CREATURE_ONLY_FIELDS` (`F_STATUS`, `F_ALLEGIANCE`, `F_SEX`, `F_CLASS_BITS`, `F_RACE`, `F_MIND`, `ABILITY_STAT`, `F_DS2_ALLEGIANCE`, DS2 `('ds2', 25)`) on non-creature objects to `0` (`('const', _CMP[op](0, c))`) in `tools/translate/core.py` (per `ref/opends/docs/reference/gplx-field-map.md`, fields with item offset `-1` read `0` in DSUN.EXE); reclassified non-creature item fields (DS1 `.86`, `item +0x0E` charges, which scripts read and write as scratch state) to `field comparison` and filed follow-up [gap-ds1-item-charges-field86](/tasks/gap-ds1-item-charges-field86.md). `todo_summary.py ds1`: 976 → 974 sites (197 → 195 assumed true, 3319 → 3313 lines; `creature field of non-creature` 6 → 0); `todo_summary.py ds2`: 3565 → 3565 sites (11999 → 11998 lines; `creature field of non-creature` 1 → 0, unfolding `GPL 311@0x020e` revealed 1 inner assignment). Proved with `noncreature_field_status` (D1RG28 `S124E127`: `GN085` stays 5 after "I do as I wish!").
