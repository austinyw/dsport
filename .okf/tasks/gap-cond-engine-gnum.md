---
type: task
title: 'DS1 translation gap: conditions on engine-computed gnum and arithmetic between globals (72 sites)'
description: 'gnum[95]/[85]/[52] hold values the engine computed (44 condition sites, 138 lines assumed true) and WORD+=/-= between globals is not expressible (28).'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: engine-computed gnum and global arithmetic

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `condition: gnum[N] holds a value the engine computed` 44 sites: gnum[95] 92 lines, gnum[85] 29, gnum[52] 17, gnum[62] 6 (G0690001 `72@0x1dc0 IF(7683)`).
- `arithmetic assignment not expressible` 28: `WORD-=(gnum[95], gnum[62])` 18 (G20304C7 `200@0x0ae4`), `WORD+=(lnum, gnum)` 4, `WORD+=(gnum, gnum)` 3. The same gnum[95] as above: one mechanism.
- The local twin is [gap-cond-engine-lnum](/tasks/gap-cond-engine-lnum.md) (lnum filled by GET_/REQUEST).

## Approach
1. Find what sets gnum[95]/[85]/[52] (REQUEST return, GET_ command, arithmetic).
2. Global-to-global arithmetic: look for a variable-operand action in GemRB (`tools/kb.py IncrementGlobal`, the GemRB actions page); else constant branches.
3. Then the conditions on them translate as plain Global tests.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
