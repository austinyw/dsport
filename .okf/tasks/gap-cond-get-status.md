---
type: task
title: 'DS1 translation gap: GET_STATUS and RAND conditions (44 sites)'
description: 'Comparisons on GET_STATUS(obj) 22 and RAND (15 in comparisons, 7 as a command).'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: GET_STATUS and RAND conditions

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- In `condition: comparison`: `GET_STATUS(name(-20)) > 2` 22 (G0760063 `76@0x010b`), `RAND(99) < gnum[77]` 15 (D1RG03.baf `GPL98@0x000b`); `condition on command RAND` 7.
- GemRB: `RandomNum(range, n)` / `RandomNumGT/LT`; status: find what GET_STATUS returns (dead/held/...?).

## Approach
1. RAND against a constant -> `RandomNumLT`; against a global -> a few constant branches if the global is constant-set.
2. GET_STATUS: find the values and map to `Dead`/`StateCheck`.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
