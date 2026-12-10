---
type: task
title: 'Library runner: access violation when the D1RG27 zombie dies (range_mirror)'
description: 'logic_runner.exe crashes (c0000005) a few ticks after ActionOverride("DS235",Kill(Myself)) in D1RG27, in 2 of 3 runs on main''s runner too, so range_mirror cannot move to "runner": "lib".'
status: draft
task_state: done
verify: [range_mirror, range_creature_pair, cell_door]
parent: library-runner-travel-and-steps
priority: 4
size: S
depends_on: []
touches: [tools/lib_ticks/logic_runner.cpp, tools/lib_ticks.py, tests/scenarios/range_mirror.json]
tags: [harness, testing, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T00:00:00Z
---

# Library runner: crash on the D1RG27 zombie's death

## Context
- `range_mirror` (D1RG27, start [3128, 2490]) jumps the party next to Zombie DS235, then runs `ActionOverride("DS235",Kill(Myself))`. On the library runner the process takes an access violation during the next ticks (`RUN crash range_mirror code=c0000005 during tick 39` / `44`). The log's last lines before it: `[Actor/COMBAT]: Damage animation type: 13`, `[Movable/WARN]: Stance overridden by death`.
- Not caused by [library-runner-travel-and-steps](/tasks/library-runner-travel-and-steps.md): main's `logic_runner.exe` on the same commands (`PARTYDO` written as four `DO`) crashed 2 of 3 runs at tick 44 (2026-12-08). With that task's runner it crashed in 5 of 9 runs (alone or after `cell_door`) and passed in the others.
- `range_creature_pair` (also a `Kill(Myself)`, D1RG26) does not crash. So something specific to this death does: a death VVC or animation, a projectile, or a script reacting to it.

## Approach
- Have the runner's `Crash` print the exception address and module offset (`GetExceptionInformation()->ExceptionRecord`), then resolve it against `gemrb_core.pdb` (the ship build has pdbs next to each binary) to find the function. Fix it the runner's way: a guarded or skipped GUI path, as `NullScriptEngine` does for script calls. Never change GemRB.

## Done when
`range_mirror` passes on the runner in 5 of 5 runs (and fails with an expect broken), and is marked `"runner": "lib"`.

## Result (2026-12-10)
- The crash stack (new `RUN crashinfo`/`RUN crashframe` lines, dbghelp `StackWalk64` over the ship pdbs): `WindowManager::SetCursorFeedback` (read of 0, the null window manager) ← `GameControl::SetCutSceneMode` ← `Interface::SetCutSceneMode(false)` ← `BeginDialog` (GSUtils.cpp:1241) ← `ProcessActions`. The Zombie's death spawns the narrator `d1nar000` (`DSNARR.bcs`), whose dialog `s051423d` starts a few ticks later; when it started before the scenario's last check (tick 44 of 45) the runner died. So not death-specific, and the same crash as `creature_equipment`'s `StartDialogOverride`.
- Fix (runner only, no GemRB change): `PatchExport` (generalised from the `Map::InitActors` patch) points the exported `WindowManager::SetCursorFeedback` at a no-op. The dialog then opens and freezes scripts (`RUN frozen gametime=36046 dialog=1`), as in the game.
- Checks: `range_mirror` PASS 5/5 on the runner (45 ticks); a copy with 3 s more after the death (the dialog always opens, 90 ticks) PASS; the last expect inverted FAILs (`expect FAIL dead Zombie leaves the count`). `creature_equipment` now PASSes on the runner too (15 ticks); moving it is follow-up [library-runner-creature-equipment](/tasks/library-runner-creature-equipment.md). `range_mirror` is `"runner": "lib"`.