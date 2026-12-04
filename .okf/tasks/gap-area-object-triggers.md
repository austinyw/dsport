---
type: task
title: 'DS1 translation gap: USE/ATTACK/INLOS/LOOK triggers on an area object (28 sites)'
description: 'Triggers registered on an object that becomes the area itself have no GemRB event.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: triggers on area objects

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `object N: no GemRB event for this trigger on a area` 28: CREATE_USE_TRIGGER 13 (rgn08 D1RG08.baf `GPL210@0x003d`), CREATE_ATTACK_TRIGGER 9 (D1RG02.baf `GPL96@0x0739`), INLOS 4, LOOK 2.
- DS2's twin (pseudo-objects 2975/2976) was solved with per-use info points: object-triggers.md, "DS2 event pseudo-objects".

## Approach
1. Find what the object is in DS1 (the region object? scenery?).
2. Reuse the DS2 pseudo-object approach where it fits; record the rest.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
