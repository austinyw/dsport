---
type: task
title: 'DS1 translation gap: CLEAR_LOS of a computed object (26 sites)'
description: '`CLEAR_LOS(gname[6])` resets a line-of-sight trigger of the handler actor.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/actions.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: CLEAR_LOS(gname[6])

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `CLEAR_LOS of a computed object` 26, all `CLEAR_LOS(gname[6])` (G20809E0 `208@0x09e0`; 15 only in script dialogs, S08099EE `80@0x0860`).
- Pairs with [gap-trigger-computed-handler](/tasks/gap-trigger-computed-handler.md): same register, same handler kinds.

## Approach
1. Resolve gname[6] per actor copy as in gap-trigger-computed-handler.
2. Map to resetting that actor's LOS registration variable.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
