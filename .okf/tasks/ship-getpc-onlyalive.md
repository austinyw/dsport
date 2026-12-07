---
type: task
title: 'Put the GetPC(onlyAlive) fix on the ship GemRB build'
description: 'Commit the tested Game::GetPC fix on gemrb-wt\ship, rebuild ship-install, and check that ds2_pc_death, ds2_allegiance and the full suite pass; waits for the user''s answer in ds2-pc-death-crash.'
status: draft
task_state: done
forced: 'session.py finish --force by the user, 2026-12-07: verifier passed; ds2_pc_death passes; the only suite failures are the known DS2 D2RG44 hangs and load timeouts'
priority: 4
size: S
depends_on: [/tasks/ds2-pc-death-crash.md]
touches: [.okf/reference/gemrb-source-build.md, tests/scenarios/ds2_pc_death.json]
tags: [gemrb, ds2, crash, claude-only]
verify: [ds2_pc_death]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T14:00:00Z
---

# Put the GetPC(onlyAlive) fix on the ship GemRB build

**Opened (agent, 2026-12-03):** the work that waits for the user's answer in [ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md); do it the way the user chose there.

## Waiting for the user (agent, 2026-12-06, after verifier fail 1)
**Fixed from verifier fail 1:** `verify: [ds2_pc_death]` added; `ds2_pc_death.json` says `"covers_existing"`. The fix is in GemRB's `ship-install`, which main's game uses too, so a `--prove` run would pass on both sides. Dry run of `receipt.check` (as `session.py finish` calls it) after that: the prove problem is gone ("new scenario ds2_pc_death covers existing behaviour").

**Blocked: the DS2 suite gate.** Branch merged with main at `b537791c` (main `66db7f3c`), DS2 rebuilt, `harness.py --all --ds2` run twice (`-j4`, then `-j2`, 12-16 `gemrb.exe` from other workers running): 19/22 both times, `ds2_pc_death` PASS (40 s). Failing, with their reruns: `ds2_death_give` (282 s, `run.log` stops loading D2RG44's `DS4xx.bcs`, [pitfalls.md:87](/project/pitfalls.md), [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md)), `ds2_journal_end` (402 s, same trip), and `ds2_allegiance` (`ready` at 47 s of its 60 s timeout, every expect passed, then timeout: pitfalls.md:89). Main's latest DS2 baseline (`7e84301`, 06:24) has `failed: []`, so the gate refuses them. The branch only adds a scenario and task text, so these failures are load timeouts, not its change.

**Your step:** with the workers stopped (or few GemRB instances running), in the worktree run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2`, then `session.py finish ship-getpc-onlyalive`. If they still fail on an idle machine, `--force "<reason>"` is yours to decide.

## Installed (agent, 2026-12-06): reopened by the user
`ship-install` already has the fix: its `gemrb_core.dll` is byte-identical to `gemrb-build\ship\gemrb\RelWithDebInfo\gemrb_core.dll` (SHA-256 `C07A5677...`), built 2026-12-05 22:50 from `gemrb-wt\ship`, which contains `a09249002` (the commits after it were re-stamped at 22:24 that evening). The install step below is done; do steps 2-3 of the Approach.

## Waiting for the user (agent, 2026-12-05)
**Done:** the fix is committed on `gemrb-wt\ship` as `a09249002` (signed, `G`; same message as the upstream PR minus the unit-test paragraph), and `gemrb-build\ship` is rebuilt with it (`--only build`, no install).

**Not done: installing into `ship-install`.** You chose "rebuild `ship-install` when no workers run", and this task is only ever claimed by an unattended worker while `workers.py` runs: at claim time 8 workers had 7 `gemrb.exe` running from `ship-install` (their DLLs are locked, so an install would fail half-way or break their runs). A worker cannot meet that condition.

**Your step**, with the workers stopped and no `gemrb.exe` running (one line, a few seconds):
```
& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" D:\Downloads\gemrb\dsport\tools\gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship --only install
```
Then set this task `open` again: the next session does steps 2-3 of the Approach (add `ds2_pc_death`, rebuild Stage B, run the suites, update the build doc, delete `test-getpc-onlyalive`). Alternative if you'd rather not stop the workers: say so here, and a session builds a second install (`ship-getpc` -> `gemrb-build\ship-getpc-install`) and points `paths.GEMRB`'s default at it.

## Goal
`paths.GEMRB` (`gemrb-build\ship-install`, "the shipped commit plus our pending fixes") survives a party member's death: `ds2_pc_death` passes on it.

**Result (agent, 2026-12-06):** `tests/scenarios/ds2_pc_death.json` added; it passes on `ship-install` (run log `GemRBPath=...\ship-install`: `death Terrannus`, expects 2/2, 21 s, steps done). Build doc notes the install. `gemrb-wt\test-getpc-onlyalive` (a no-`.git` copy of `ship` at `db591ffa3` with older working files; nothing that `ship` lacks) and `gemrb-build\test-getpc-onlyalive[-install]` deleted. Suites on `ed898e4a`: DS1 136/136 (`receipt-ds1.json`; flaky on rerun: pause_save_quit, search_flag, store_window, yes_no_exit); DS2 19/21 with `ds2_pc_death` passing and `ds2_allegiance` passing on rerun; `ds2_death_give` and `ds2_journal_end` fail (no done event, exit code 1), both already failing on main's baseline and tracked in their own tasks.

## Context
- The fix and why: [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md). Tested build: `gemrb-build\test-getpc-onlyalive-install` (source `gemrb-wt\test-getpc-onlyalive`, a copy of `ship` with only `gemrb/core/Game.cpp` changed); run a scenario on it with `$env:DS_GEMRB=<that install>` and `--stale-ok`.
- Rebuilding `ship-install` replaces DLLs that every session's harness runs load: do it when no other session runs GemRB (or build into a new install and switch `paths.GEMRB`), as the user decides.

## Approach
1. Commit the change on `gemrb-wt\ship` (signed), `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`.
2. Add the probe scenario from [ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md) as `tests/scenarios/ds2_pc_death.json`. Rebuild the game Stage B (the build stamp records the GemRB), run `harness.py ds2_pc_death`, `harness.py --all --ds2` and the DS1 suite.
3. Record the pending fix in [GemRB source build](/reference/gemrb-source-build.md); delete `gemrb-wt\test-getpc-onlyalive` and its build.

## Done when
`ds2_pc_death` and `harness.py --all --ds2` pass on the default GemRB.

## Depends on
- [ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md) (the user's answer)

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: 2_allegiance, ds2_door, ds2_intr_first_visit ship-getpc-onlyalive: merge refused (nothing merged), the suite gate (finish-suite-gate): new scenario ds2_pc_death has no prove entry (D:\Downloads\gemrb\dsport\.claude\worktrees\ship-getpc-onlyalive\build\prove.json): run `tools/harness.py --prove ds2_pc_death` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it task ship-getpc-onlyalive has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - My `harness.py --all --ds2` run gave 19/21 with `ds2_pc_death` passing on `ship-install`; the two failures, `ds2_death_give` and `ds2_journal_end`, were already failing on main per `baseline-regression-2026-12-06-1.md`.
- check-scenarios: pass - `ds2_pc_death` only uses `Kill(Player2)` to cause the death; the code under test (GetPC as the game's scripts call it after a death) runs on its own, and the real check is that the run reaches "steps done" instead of crashing (my run did, at 30.6 s).
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/ds2_pc_death.json`; no existing scenario changed.
- check-todo-delta: n/a - This is not a translator task; it adds no tools/ds1_* or tools/ds2_* translation or script patch.
- check-followups: pass - The new `ds2-allegiance-full-party.md` (proposed) rechecks `ds2_allegiance`'s one-PC workaround, which is not part of this task's Done-when.
