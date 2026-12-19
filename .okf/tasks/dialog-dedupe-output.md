---
type: task
title: 'Dialogs: write each distinct script-started dialog once and point every caller at it'
description: 'DS1 writes 434 MB (43%) of its 1,004 MB of dialogs as exact copies of other dialogs (the ten 56-57 MB S125… files are 3 distinct dialogs); collapse identical output after translation so each is compiled and shipped once.'
status: draft
task_state: open
parent: workflow-improvement-plan
priority: 1
size: M
depends_on: []
touches: [tools/translate/driver.py, tools/build_game.py, tools/build_ds2.py, tests/scenarios]
tags: [build-speed, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T03:00:00Z
---

# Dialogs: write each distinct script-started dialog once

**User request (2026-12-19):** the dialogs are not that complex; find why the translation output is so large and cut it.

**Why:** a script-started dialog gets one copy per entry key (`driver.py`, `script_dialog`: the key holds the call `stack`, the `gname` values and the seed). Many copies come out byte-identical apart from their name and header comment. Measured 2026-12-19 on main's `work/<game>/src/dlg` (body hashed with the dialog's own name masked):

| Game | Dialogs | Distinct | Exact copies |
|---|---|---|---|
| DS1 | 1,537 (1,004 MB) | 1,238 | 434 MB (43%) |
| DS2 | 2,035 (652 MB) | 1,660 | 44 MB (7%) |

Largest groups: DS1 `S1253894`/`S1256226`/`S1258B63`/`S125D1D1` (57.2 MB each, one dialog), `S1258C61`/`S125AAB9`/`S125C4C1`/`S125E219` (55.7 MB), `S1252C7C`/`S125777D` (57.2 MB); DS2 `S137850D`/`E`/`F` (11 MB, the caravan prompt).

This task saves disk, install size and Stage B compile time. It does not save Stage A translation time (each copy is still translated before the match is found): that is [dialog-dedupe-stack-key](/tasks/dialog-dedupe-stack-key.md).

## Approach
- After the dialog jobs finish, group dialogs whose output is identical with the name masked; keep one file per group and point every reference (BAF `StartDialog…`, `dialog_hosts`, creature/area dialog fields) at it.
- **Names scenarios use stay valid.** 83 files under `tests/scenarios` name script-started dialogs (`S00283F9`, `S0505B87`…). Either keep a used name as the group's kept name, or rename it in the scenario with no expectation, wait or timeout changed (`scenario-assertion-diff` flags that).
- The choice of kept name must be stable across builds (e.g. the lowest name in the group), so scenarios and saves do not churn.
- Commit after each step that works, so a capped or stopped session resumes from it.

## Done when
- DS1 and DS2 full Stage A: dialog output size before/after in the Result; no two remaining dialogs identical with the name masked.
- Every kept dialog is byte-identical to its pre-change self apart from name and header; the references that moved are listed by count.
- `harness.py --all` and `harness.py --all --ds2` pass (or fail only as main's baseline does).
- Stage B time before/after for both games in the Result.
