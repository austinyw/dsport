---
type: task
title: 'Door toggles and door cells'
description: 'TOGGLE_STATE on a door and the BLOCK/UNBLOCK_CELL calls on its cells become OpenDoor/CloseDoor; other cells become their own task.'
status: draft
task_state: done
priority: 1
size: M
depends_on: [/tasks/are-door-entries.md]
touches: [tools/translate/actions.py, tools/translate/driver.py, tools/translate/core.py, tests/scenarios/arena_opening.json]
tags: [doors, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
---

# Door toggles and door cells

## Goal
Result (2026-11-26): done. REQUEST 5 on gate 2059 + the following BLOCK/UNBLOCK_CELL → CloseDoor+Lock / Unlock+OpenDoor ([Translator internals](/translation/translator-internals.md), Doors). TODOs TOGGLE_STATE 78 → 74, BLOCK_CELL 14 → 8, UNBLOCK_CELL 52 → 50; the rest: [block-cells-general](/tasks/block-cells-general.md). `arena_opening` (11 expects) checks the gate closed, opened by stage 1, closed behind the party; all 15 scenarios pass.

The arena scripts (MAS 42, GPL 2) work the pen gate 2059 with `REQUEST(5, name(-2059))` plus `REQUEST(10/11, gname[7], 30|31, 21)`. Translate REQUEST 5 on a door object to a toggle (`OpenState` → CloseDoor/OpenDoor), and drop BLOCK/UNBLOCK_CELL calls that hit the cells of a door toggled in the same handler.

## Context
- REQUEST 5 toggles object flag 0x40 and plays the header byte 0x44 sequence (slot 0 when switching back).
- Remaining BLOCK/UNBLOCK_CELL uses (52 UNBLOCK in all, e.g. G00503A3 cells 44-46,23) need a generic mechanism (invisible door with impeded cells only): make that a new task.

## Done when
`arena_opening` (extended) shows the gate closed at the start, opened by the GPL 2 stage, and the party walking out of the pen through it (the parent task's acceptance check).

## Depends on
- [ARE door entries](/tasks/are-door-entries.md)
