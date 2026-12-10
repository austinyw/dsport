---
type: task
title: 'DS1: TELEPORT back from storage issued by another area''s script cannot find the actor'
description: 'MoveGlobal/Activate of a stored (hidden) object from a script in a different area finds nothing in GemRB.'
status: draft
task_state: proposed
parent: gap-teleport-storage-return
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, teleport]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T08:00:00Z
---

# Cross-area returns from storage

**Opened (agent, 2026-12-10):** from [gap-teleport-storage-return](/tasks/gap-teleport-storage-return.md).

## Context
- Storage TELEPORTs of returning objects are now `Deactivate` in place, returns `Activate` + `JumpToPoint`/`MoveGlobal`.
- GemRB `GetScriptableFromObject` (ship `core/GameScript/Matching.cpp:364`) looks only in the sender's area, then PCs/NPCs. A return run from another area's script finds nothing: e.g. object 75 stored by GPL 38/41 (D1RG1F) and brought to region 10 by GPL 62@0x1328 (D1RG0A, `MoveGlobal`); object 19 stored by MAS 2 and returned by GPL 62@0x1303 (DS19 is not placed in any area yaml). This predates the storage change (the old `MoveGlobal` had the same lookup).

## Approach
1. List the returns whose sender area differs from the object's placed area (and objects placed nowhere).
2. Options: run the return in the object's area (a global flag the object's area script polls, then `Activate` + `JumpToPoint` there), or `CreateCreature` a copy at the destination when the original is unreachable.

## Justification
Without it those objects never reappear where the story expects them (object 75 in region 10).

## Done when
A scenario for object 75's return to D1RG0A passes and `harness.py --all` passes.
