---
type: task
title: 'DS1 translation gap: TOGGLE_STATE left after toggle-state-objects (15 sites)'
description: 'REQUEST 5 on named objects (9) and on gname[8] / NUMTONAME(lnum) (6) is still a TODO.'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [tools/translate/actions.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: remaining TOGGLE_STATE

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `TOGGLE_STATE: toggle the object's state and play its animation` 15: `REQUEST(5, name(-1308), 0, 0)` 9 (rgn05 DS1308.baf `GPL154@0x01b7`), `REQUEST(5, gname[8], 0, 0)` 5 (rgn03 DS116.baf `GPL206@0x04b9`), NUMTONAME 1.
- [toggle-state-objects](/tasks/toggle-state-objects.md) and [door-toggle-and-cells](/tasks/door-toggle-and-cells.md) (done) cover doors and objects with a second state picture.

## Approach
1. Find why the 9 named objects were not covered (no second SCMD state? not placed?).
2. gname[8]: resolve per registration.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
