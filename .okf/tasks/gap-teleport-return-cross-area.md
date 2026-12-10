---
type: task
title: 'DS1: TELEPORT back from storage issued by another area''s script cannot find the actor'
description: 'MoveGlobal/Activate of a stored (hidden) object from a script in a different area finds nothing in GemRB.'
status: draft
task_state: done
parent: gap-teleport-storage-return
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios]
verify: [storage_return_cross_area, storage_return]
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

## Result
**Result (agent, 2026-12-10):** a storage TELEPORT of a returning object is now `ActionOverride(obj,MakeGlobal())` + `ActionOverride(obj,Deactivate(Myself))` (`actions.py` TELEPORT): the hidden actor is a global NPC, which GemRB's `GetScriptableFromObject` finds from any area (`FindNPC`). Every return of a returning object is `Activate` + `MoveGlobal` (also into the script's own area: `JumpToPoint` would keep the actor on the map it was stored in). Scenario `storage_return_cross_area`: Uskuye (75) stored by the D1RG1F init, the party in D1RG0A, the return's actions bring him there; `--prove`: main's game FAIL 3/5, this build PASS 5/5. `storage_return` still passes (3/3).
- Step 1 (list): in area BAFs the storage/return pairs are same-area (0B, 29) or have the return in a dialog (area unknown at build time: 1297 stored by D1RG09 exits, returned to D1RG1E by the region-29 dialog G134004E; 28, 32, 144, 192 and others are returned by dialogs too), so the fix is global rather than per site.
- GPL 62@0x1328 itself (and 0x1303 for 19) is not in the build: handler 3 of object 1297 never translates COMPARE(gnum[49]) cases 2/3. The return there is of the arena helper CLONE'd at 0x0698 in D1RG0A, not of the D1RG1F original. Filed [handler-1297-compare-cases](/tasks/handler-1297-compare-cases.md) (proposed). The scenario's return step therefore runs the translator's actions for that site with `ExecuteString` (the storage is the real init path).
- Edge: the hide now lands when the object runs its own queue (same tick or the next; after a dialog that freezes scripts).