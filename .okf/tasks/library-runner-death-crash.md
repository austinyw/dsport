---
type: task
title: 'Library runner: access violation when the D1RG27 zombie dies (range_mirror)'
description: 'logic_runner.exe crashes (c0000005) a few ticks after ActionOverride("DS235",Kill(Myself)) in D1RG27, in 2 of 3 runs on main''s runner too, so range_mirror cannot move to "runner": "lib".'
status: draft
task_state: open
parent: library-runner-travel-and-steps
priority: 4
size: S
depends_on: []
touches: [tools/lib_ticks/logic_runner.cpp, tests/scenarios/range_mirror.json]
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
