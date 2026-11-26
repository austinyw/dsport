---
type: task
title: 'SET_DOOR (REQUEST 2)'
description: 'Translate REQUEST(2, door, a, 1) to OpenDoor/CloseDoor on both leaves.'
status: draft
task_state: done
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
Result (2026-11-26): done. 56 of 160 translated; 102 left are on doors that are actors today (2145, 2155, 2141, 2143, 2151, ...: [Using doors](/tasks/door-use-semantics.md)), 2 computed (`NUMTONAME(gnum[59])`). Scenario `set_door`: the lever 2268 in 1D opens and closes door 2181.

`REQUEST(2, door, 0, 1)` → `OpenDoor("DS<oid>")`, `a = 1` → `CloseDoor`, for the named door and its other leaf. 160 TODOs today (regions 1C 1D 1E 29 2C and script dialogs); `NUMTONAME(gnum[59])` stays TODO.

## Context
- DS: forced, so locked or stuck doors move too; both leaves get the same flags.
- GemRB `OpenDoor` from a non-actor (area script, info point) calls `SetDoorOpen` directly; from an actor it tries to unlock first, so emit `Unlock` before `OpenDoor` when the door may be locked.

## Done when
TODO count for SET_DOOR drops to the computed cases; scenario `set_door` runs a handler that opens a door (lever 2268 → door 2181 in region 1D; 2145 is an actor door) and checks `OpenState`.

## Depends on
- [ARE door entries](/tasks/are-door-entries.md)
