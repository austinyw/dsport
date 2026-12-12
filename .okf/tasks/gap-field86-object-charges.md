---
type: task
title: 'DS1 translation gap: field 86 (an object''s charges) as a per-object counter'
description: 'Reads and writes of obj.86 (item-record charges) on ruins, levers and wells: ~50 TODO sites in GPL 86, 124, 164, 191, 198; map them to a per-object GLOBAL like DS2 field 7.'
status: draft
task_state: proposed
parent: gap-setrecord-rest
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS1 gap: field 86, an object's charges

**Opened (agent, 2026-12-12):** from [gap-setrecord-rest](/tasks/gap-setrecord-rest.md), which mapped SETRECORD of field 74 and left field 86 because it is a game-wide counter, not a one-off write.

## Context
- Field 86 is on non-creature objects (info points / item records): object 1642 "Ruins" (`extract/ds1/records/item_records.json`, `rdff` 1642) has `charges: 3`, and GPL 164 counts it down per removed rock (`lnum[0] = obj_special(0x28).86; WORD_DEC(lnum[0]); SETRECORD obj_special(0x28).86 = lnum[0]`, 164@0x0142..0x014d) and tests `== 0` ("There aren't any pieces of rock...", 164@0x0094). So 86 is most likely the item record's charges byte (DS2's equivalent is field 7, item +0x0D, `core.F_DS2_FIELD7`). Confirm against the GPLX 1 field map (`ref/opends` gplx-field-map) before mapping.
- TODO sites in the DS1 build at main 64b8f59c (grep `\)\.86\b` in `work/ds1/src/baf` and `dlg`): GPL 86@0x0084/0x0276 (`!= 0` test, `= 1`; D1RG0507/0508/1E0A/271C, S0869C02), GPL 124@0x090c/0x091e (D1RG2809..280E), GPL 164 (D1RG0601..0607, S16404E5..E8, G1640295, S164486B), GPL 191@0x0268 (D1RG1E), GPL 198 (DS1278/DS1279, D1RG1E0C, S1982DDF, S19868DC: `SETRECORD (obj 1278).86 = 0`).

## Approach
1. Confirm field 86 = item charges (GPLX 1 map or the record offset).
2. Per-object GLOBAL like `F7_<oid>` (core.field7_var / field7_set_actions), but storing `charges - value` (or the value with a seeded start) so an object's record charges (non-zero, e.g. 3) is the start value without a seed block: reads `obj.86 op k` -> `Global(var, c - k)` etc., `lnum = obj.86` -> `SetGlobal(lnum,c)` + `GlobalSubGlobal(lnum,var)`, `obj.86 = x` -> `SetGlobal(var,c)` + `GlobalSubGlobal(var,x)`.
3. A scenario on the most common form (GPL 164 ruins in D1RG06: the third rock removal reports none left).

## Done when
Field-86 TODO sites drop (before/after from `tools/todo_summary.py ds1 --top 200`), the scenario passes, and `harness.py --all` passes.
