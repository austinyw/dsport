---
type: task
title: 'DS1 translation gap: CREATE_*_TRIGGER on a computed object (47 sites)'
description: 'NOORDERS 28, NOTINLOS 9, INLOS 8, ATTACK 2 triggers registered on gname[6] or a special field.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: triggers registered on computed objects

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `CREATE_NOORDERS_TRIGGER with a computed object/handler` 28: `CREATE_NOORDERS_TRIGGER(0, 0, gname[6])` 25 (G0590001 `59@0x05ca`), `(special 40).72` 3 (DS104.baf `GPL21@0x03fb`). NOTINLOS 9 (S051C074 `51@0x1b1c`), INLOS 8, ATTACK 2.
- gname[6] is the actor of the running handler; registrations on constants already work (object-triggers.md).

## Approach
1. Where the handler runs per actor copy, gname[6] is that actor: register on it.
2. A NOORDERS trigger with offset 0 (`(0, 0, x)`) clears the trigger: map to resetting the registration variable.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
