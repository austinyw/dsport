---
type: task
title: 'SET_DOOR (REQUEST 2)'
description: 'Translate REQUEST(2, door, a, 1) to OpenDoor/CloseDoor on both leaves.'
status: draft
task_state: open
priority: 1
size: S
depends_on: [/tasks/are-door-entries.md]
touches: [tools/translate/actions.py, tests/scenarios/set_door.json]
tags: [doors, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
---

# SET_DOOR (REQUEST 2)

## Goal
`REQUEST(2, door, 0, 1)` → `OpenDoor("DS<oid>")`, `a = 1` → `CloseDoor`, for the named door and its other leaf. 160 TODOs today (regions 1C 1D 1E 29 2C and script dialogs); `NUMTONAME(gnum[59])` stays TODO.

## Context
- DS: forced, so locked or stuck doors move too; both leaves get the same flags.
- GemRB `OpenDoor` from a non-actor (area script, info point) calls `SetDoorOpen` directly; from an actor it tries to unlock first, so emit `Unlock` before `OpenDoor` when the door may be locked.

## Done when
TODO count for SET_DOOR drops to the computed cases; scenario `set_door` runs a handler that opens a door (e.g. 2145 in region 1D) and checks `OpenState("DS2145",TRUE)`.

## Depends on
- [ARE door entries](/tasks/are-door-entries.md)
