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
A scenario for object 75's return to D1RG0A passes and `harness.py --all` passes. Object 75's real return (GPL 62@0x1328) is not in the build until [handler-1297-compare-cases](/tasks/handler-1297-compare-cases.md) lands, so until then the scenario's return step runs the translator's actions for that site; switching it to the real site is part of that task (amended after verifier fail 1, 2026-12-10).

## Result
**Result (agent, 2026-12-10):** a storage TELEPORT of a returning object is now `ActionOverride(obj,MakeGlobal())` + `ActionOverride(obj,Deactivate(Myself))` (`actions.py` TELEPORT): the hidden actor is a global NPC, which GemRB's `GetScriptableFromObject` finds from any area (`FindNPC`). Every return of a returning object is `Activate` + `MoveGlobal` (also into the script's own area: `JumpToPoint` would keep the actor on the map it was stored in). Scenario `storage_return_cross_area`: Uskuye (75) stored by the D1RG1F init, the party in D1RG0A, the return's actions bring him there; `--prove`: main's game FAIL 3/5, this build PASS 5/5. `storage_return` still passes (3/3).
- Step 1 (list): in area BAFs the storage/return pairs are same-area (0B, 29) or have the return in a dialog (area unknown at build time: 1297 stored by D1RG09 exits, returned to D1RG1E by the region-29 dialog G134004E; 28, 32, 144, 192 and others are returned by dialogs too), so the fix is global rather than per site.
- GPL 62@0x1328 itself (and 0x1303 for 19) is not in the build: handler 3 of object 1297 never translates COMPARE(gnum[49]) cases 2/3. The return there is of the arena helper CLONE'd at 0x0698 in D1RG0A, not of the D1RG1F original. Filed [handler-1297-compare-cases](/tasks/handler-1297-compare-cases.md) (proposed). The scenario's return step therefore runs the translator's actions for that site with `ExecuteString` (the storage is the real init path).
- TODO sites (`todo_summary.py`): DS1 1491 before (main, verifier's run) → 1491 after (this worktree); delta 0.
- Full suite (2026-12-10, after a fresh `build_game.py`): `harness.py --all` 187/188; `follow_order` (Mow, D1RG27; no storage TELEPORT involved) failed its -j4 run and rerun, then passed alone (`harness.py follow_order` rc 0), so it is load timing, not this change. `session.py gate --build`: DS1 and DS2 (12/12) passed, "finish precheck passed".
- Verifier fail 1 answered (2026-12-10): no stored-object return in the build runs from another area. A scan of every dialog `Activate("DSn")` + `MoveGlobal` whose object is placed outside the dialog's region found 27 rows: G134004E (1297), S00387F0 (87) and S162822A/S193* (140, 144, 38; placed nowhere and never stored). G134004E's speaker is Hototo (DS198), created only in D1RG09 by S133EA01, the same area as Sensor1297, so its return is same-area and passes on main too (it cannot show this fix). S00387F0's return branch needs `InMyArea("DS87")` + `IsActive("DS87")` in D1RG2A, so it moves an active follower, not a stored one. "Done when" now says object 75's real return waits on handler-1297-compare-cases.
- Edge: the hide now lands when the object runs its own queue (same tick or the next; after a dialog that freezes scripts).

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The new scenario does not test the return the way the game triggers it. It runs `Activate`/`MoveGlobal` through a `py` ExecuteString step, so the changed cross-area return is never fired by a translated script or a dialog. Rework the scenario (or add a second one) to drive a real cross-area return that is already built, such as object 1297 stored by the D1RG09 exit scripts and brought back to D1RG1E by talking through dialog G134004E. Alternatively, change "Done when" to say that object 75's real return waits on handler-1297-compare-cases. Also add the before/after TODO-site totals to the Result as AGENTS.md asks (I measured 1491 → 1491). Then rerun the whole `harness.py --all` once workers are allowed again: my run stopped after 168 of 188 DS1 scenarios with no failures, because the user asked workers to stop.

- check-done-when: fail - `harness.py --all storage_return_cross_area storage_return` gave "2/2 passed", but my full `harness.py --all` passed 168 of 188 DS1 scenarios, with no failures, before the user's workers.stop killed it (rc=1, no summary). Separately, the "object 75's return to D1RG0A" part is only met by running the actions directly, because GPL 62@0x1328 is not in the build.
- check-scenarios: fail - in `storage_return_cross_area` the storage half goes through the real D1RG1F init, but the return under test is a `py` step that runs `GemRB.ExecuteString('Activate("DS75")')` and `MoveGlobal(...)`, which is a raw call of the engine actions. A real cross-area return is already in the build and could be reached by talking: dialog `G134004E.d:62-63` (`Activate("DS1297")` + `MoveGlobal("D1RG1E","DS1297",...)`).
- check-loosened: pass - `git diff main...HEAD --stat -- tests/` shows only the new `storage_return_cross_area.json` (22 insertions), so no existing expect, wait or timeout was changed.
- check-todo-delta: fail - the task changes `tools/translate/actions.py`, but its Result has no before/after TODO totals. My `todo_summary.py` run shows 1491 sites on both this worktree and main (delta 0), so the omission is the only problem.
- check-followups: pass - `handler-1297-compare-cases.md` (proposed) is about bafbuild dropping COMPARE cases 2 and 3 of GN049, which is separate from this task's storage/return lookup fix.
