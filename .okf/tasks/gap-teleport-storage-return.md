---
type: task
title: 'DS1 translation gap: TELEPORT to storage region 255 of an object that comes back (28 sites)'
description: 'Objects moved to region 255 (storage) and teleported back later are left in place today.'
status: draft
task_state: in-progress
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: storage teleports

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `TELEPORT to region N (storage) of an object that comes back later` 28: `TELEPORT(name(-19), 255, 99, 99, 0)` 22 (rgn02 D1RG02.baf `MAS2@0x0006`), `TELEPORT(gname[6], 255, ...)` 6 (DS114.baf `GPL74@0x0004`).
- Teleports to storage of objects that never come back already map to removal.

## Approach
1. List per object where it comes back.
2. Map storage to a hidden state (or a move to a holding area) and the return TELEPORT to the matching move back.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
