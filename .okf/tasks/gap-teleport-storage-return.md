---
type: task
title: 'DS1 translation gap: TELEPORT to storage region 255 of an object that comes back (28 sites)'
description: 'Objects moved to region 255 (storage) and teleported back later are left in place today.'
status: draft
task_state: done
verify: [storage_return]
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: storage teleports

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `TELEPORT to region N (storage) of an object that comes back later` 28: `TELEPORT(name(-19), 255, 99, 99, 0)` 22 (rgn02 D1RG02.baf `MAS2@0x0006`), `TELEPORT(gname[6], 255, ...)` 6 (DS114.baf `GPL74@0x0004`).
- Teleports to storage of objects that never come back already map to removal.

## Approach
1. List per object where it comes back.
2. Map storage to a hidden state (or a move to a holding area) and the return TELEPORT to the matching move back.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result
**Result (agent, 2026-12-10):** done. A storage TELEPORT of a returning object becomes `Deactivate(obj)` (hidden in place; extra action 410 in `gen_ids.py`), its TELEPORTs into a real region start with `Activate(obj)`, and presence tests of these objects add `IsActive` (`core.here_formula`, `core.STORED_NAMES`), since GemRB still finds a hidden actor by name. Not a holding area: `GetScriptableFromObject` (ship Matching.cpp) only searches the sender's area plus PCs/NPCs, so a moved actor could not be found by a later return. `todo_summary.py ds1`: group "TELEPORT to region N (...) of an object that comes back later" 25 → 0; all sites 1568 → 1543. Scenario `storage_return` (Chahl 110, D1RG0B init, GPL 177@0x00f8 store / @0x01c8 return) passes; `harness.py --all` 171/171; `session.py gate --build` passed DS1 + DS2.
- FYI: D1RG29.baf grows 7,640 → 36,752 lines (blocks 173 → 274): the MAS 41 init paths that hit the old TODOs now translate on (Deactivate of 29/180/181/183/229/87, Activate of 37) and branch on the new `IsActive` literals. The build compiles it and the suite passes.
- Follow-up: [gap-teleport-return-cross-area](/tasks/gap-teleport-return-cross-area.md) (returns from another area's script cannot find the stored actor).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: port-storage-return gap-teleport-storage-return: merge refused (nothing merged), the suite gate (finish-suite-gate): new scenario storage_return has no prove entry (D:\Downloads\gemrb\dsport\.claude\worktrees\gap-teleport-storage-return\build\prove.json): run `tools/harness.py --prove storage_return` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it task gap-teleport-storage-return has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

Fixed (agent, 2026-12-10): added `verify: [storage_return]`; `harness.py --prove storage_return` OK (main's game FAIL 2/3, this build PASS 3/3).
