---
type: task
title: 'DS1 translation gap: USE/ATTACK/INLOS/LOOK triggers on an area object (28 sites)'
description: 'Triggers registered on an object that becomes the area itself have no GemRB event.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tools/translate/bafbuild.py, tools/build_game.py, gemrb/GUIScripts/darksun/GUIINV.py]
verify: [item_use_rope]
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

## Result (2026-12-12)
**Result:** the objects were quest items (rope, grappling hook, hearts, scrolls; 13 items): DS's inventory Use. They now get a [Use] button in their info window (itemdial.2da + GUIINV.py `DialogItemWindow` patch setting the area variable `IU<oid>`), and the handler runs in the registering area's script. `todo_summary.py ds1 --top 200` group "object N: no GemRB event for this trigger on a area": 27 (main) -> 16; all sites 1313 -> 1306. Scenario `item_use_rope` passes (handler takes the use away from the rope, and at the rope opens S21083F0 "Would you like to climb down the rope?"). Notes in object-triggers.md "Item USE". Follow-ups: [gap-unplaced-object-triggers](/tasks/gap-unplaced-object-triggers.md) (the 16 left), [d1rg08-rope-spot-dialog-stuck](/tasks/d1rg08-rope-spot-dialog-stuck.md) (a dialog at the rope spot never ends, even started directly: the climb cannot complete).

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Finish

### Finish refusal 1 (2026-12-12)

Reason: gate-failed rerun still failed: ds2:ds2_exit_d2rg01
