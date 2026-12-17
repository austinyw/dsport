---
type: task
title: 'DS1 translation gap: item charges scratch field (.86) on objects'
description: 'DS1 scripts read and write field .86 (item +0x0E, charges) as a per-object scratch flag/counter (GPL 86, 124, 164, 191, 198), just like DS2 uses field .7 (F_DS2_FIELD7 -> F7_<oid>). Map .86 reads and writes to per-object globals.'
status: draft
task_state: open
parent: gap-cond-noncreature-fields
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T17:10:00Z
---

# DS1 gap: item charges scratch field (.86)

**Opened (agent, 2026-12-14)** while working on [gap-cond-noncreature-fields](/tasks/gap-cond-noncreature-fields.md): field `.86` (`item +0x0E`, charges in `GPLX 1`) was mislabeled `creature field of non-creature` on 4 sites (`GPL 86@0x0084`, `86@0x0291`, `191@0x0268`, `124@0x090c`), and also appears in `field comparison` / `assignment not expressible` in `GPL 164` and `GPL 198`.

## Context
- DS1 `.86` (`item +0x0E`, charges) is the exact DS1 counterpart of DS2 `F_DS2_FIELD7` (`item +0x0D`, charges), which `core.py` already maps to a per-object GLOBAL `F7_<oid>`.
- Scripts test `.86 == 0` / `.86 != 0` and write `SET(..., .86, 0|1)` (or read it into `lnum`) on placed objects (e.g. `GPL 86@0x0084`/`0x0276` in D1RG05/1E/27, `GPL 124@0x090c`/`0x091e` in D1RG28, `GPL 164@0x009f`/`0x0295` in D1RG06, `GPL 191@0x0268` and `GPL 198` in D1RG1E).

## Approach
1. Check whether any of the targeted objects start with non-zero `charges` in their DS1 RDFF item record (seed initial global if so, else default 0).
2. Extend `field7_var` / `field7_set_actions` (or add a DS1 `.86` equivalent) in `tools/translate/core.py`, `bafbuild.py`, and `dlgbuild.py` to map `.86` on statically known objects to a per-object GLOBAL (e.g. `F86_<oid>`).
3. Add a DS1 scenario exercising one of the `.86` sites (e.g. a one-time trigger in `GPL 86` or `GPL 124`).

## Done when
DS1 `.86` reads and writes on known objects translate to per-object globals, `tools/todo_summary.py ds1` shrinks, a scenario proves one site, and the finish gates pass.
