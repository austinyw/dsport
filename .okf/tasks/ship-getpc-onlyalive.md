---
type: task
title: 'Put the GetPC(onlyAlive) fix on the ship GemRB build'
description: 'Commit the tested Game::GetPC fix on gemrb-wt\ship, rebuild ship-install, and check that ds2_pc_death, ds2_allegiance and the full suite pass; waits for the user''s answer in ds2-pc-death-crash.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/ds2-pc-death-crash.md]
touches: [.okf/reference/gemrb-source-build.md, tests/scenarios/ds2_pc_death.json]
tags: [gemrb, ds2, crash, claude-only]
verify_none: ds2_pc_death is added only after the user installs the fixed ship build (it crashes the current ship-install); this commit changes only gemrb_build.py and docs
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T14:00:00Z
---

# Put the GetPC(onlyAlive) fix on the ship GemRB build

**Opened (agent, 2026-12-03):** the work that waits for the user's answer in [ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md); do it the way the user chose there.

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
