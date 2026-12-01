---
type: task
title: 'Concurrent builds: finish must not queue on main''s rebuild'
description: 'Several sessions finishing at once each wait minutes on build/.rebuild.lock; let builds run side by side and coalesce main rebuilds so finish returns quickly.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/session.py, tools/mainbuild.py, tools/build_game.py, tools/buildstamp.py, tools/paths.py]
tags: [workflow, build, sessions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T04:00:00Z
---

# Concurrent builds: finish must not queue on main's rebuild

## Goal
User request (2026-12-01): builds must be able to run at once. One build is short (~105 s), but when 4 sessions build at the same time they all wait on each other. After this task, `session.py finish` from several sessions at once returns within seconds of its merge, every session can keep building in its own worktree meanwhile, and main's game still ends up built from main's latest HEAD.


**Result (2026-12-01):** `finish` no longer builds. New `tools/mainbuild.py`: `finish` (and `session.py rebuild`) writes `build/.rebuild.pending` and starts a detached `mainbuild.py serve` (DETACHED_PROCESS, breakaway from the job when allowed; it outlives the agent's shell), then returns. One serve holds `build/.rebuild.lock` (others exit after 2 s of retries; the holder re-checks the flag after letting go, so no request is lost). It builds main's sources when `buildstamp.stale()` says so into `build/.next` (`DS_OUT`; Stage A still in main's `work/` under `WORK/.build.lock`), then swaps `ds1/`, `gui/`, both cfgs (paths rewritten to `build/`) and `BUILD_STAMP.json` into `build/`; saves, cache, playlogs and the user's `GemRB.log` stay. A failed build or swap leaves the old game; while GemRB runs from `build/` the swap waits (15 s polls, 24 h max), and a newer request meanwhile rebuilds `.next` first. State in `build/.rebuild.json`, shown by `session.py status` (`main build: ...`) and repeated by the next `finish` as a NOTE when failed / waiting.
Tested in this worktree (its own `build/`, same code path as main): 4 `mainbuild.py queue` at once returned in 0.1 s each, one serve ran; 3 more requests plus a source edit during its Stage A coalesced into one more build (7 requests, 2 builds) and the game ended `build fresh`. With a fake `gemrb.exe` whose command line names the build's cfg: the build finished into `.next`, the state went `waiting-for-game` with the old game untouched (STALE, stamp intact); a further edit + request during the wait rebuilt `.next`; killing the fake game let the swap run, `build fresh`, `.old` removed. A broken `tools/music.py`: state `failed`, old game and stamp intact, the next request's output repeated `failed ... main's previous game kept`; after the fix one request rebuilt it fresh. Two `build_game.py ab` at once with separate `DS_OUT`/`DS_WORK` both ended `built` (638 s each; one alone took 621 s on the same busy machine).
Not tested: four real `session.py finish` calls (they only call `mainbuild.request()`, tested above), and a swap in main while a harness run holds files without a `gemrb.exe` (the swap then fails and rolls back: state `swap-failed`). A rebuild started by an old-style `finish` that is still running when this merges holds the same lock without reading the flag: the request that hit it waits for the next finish or `session.py rebuild`. Measuring and maybe capping concurrent builds: [build-concurrency-cap](/tasks/build-concurrency-cap.md).

## Context
- Where the waiting is: `session.py finish` -> `rebuild_main()` takes the exclusive `build/.rebuild.lock` (msvcrt, 2 s polling), then rebuilds main in place with `build_game.py` (`buildstamp.stale()` picks Stage A+B or B). Each finish blocks until every earlier one has rebuilt, so N concurrent finishes cost up to N full builds of wall time, and the sessions sit idle ("waiting for another session's rebuild of main ..."). See [Task workflow](/project/task-workflow.md) "Main's game is rebuilt on finish" and [main-build-stale](/tasks/main-build-stale.md).
- Worktree builds are already separate (`paths.OUT`/`paths.WORK` per checkout), but they share CPU, disk and memory: a full build once peaked at 10.8 GB ([resume notes](/project/resume.md)), so 4 at once can thrash.
- Overlaps [main-rebuild-race](/tasks/main-rebuild-race.md) (doubled Stage A output in main's `work/` when two writers build there; seen again 2026-12-01 on stat-roll-gpl151-scenario's finish). Done 2026-12-01: every `build_game.py` stage now holds `WORK/.build.lock` (`tools/buildlock.py`, per work folder, not `build/.rebuild.lock`), so builds in different worktrees still run side by side; a staging `work/` for main's rebuild would get its own lock automatically.
- [Unattended workers](/tasks/worker-supervisor.md) make overlapping finishes common.

## Approach (suggested, not binding)
- **Coalesce, don't queue**: `finish` records "main needs a rebuild" and returns. One rebuilder at a time (a detached process holding the lock) builds main's current HEAD; merges that land during its build set the flag again and get one more build at the end, not one each. A finish that finds a rebuilder running just leaves the flag.
- **Build aside, swap in**: the main rebuild writes into a staging `work/` + `build/` (e.g. `build.next/`) and swaps it in when it ends `built`, so a failed or half-done rebuild never leaves main's game broken, and a running game blocks only the swap (retry later), not the build. This also removes the shared-`work/` race of main-rebuild-race.
- Status: `session.py status` shows whether a main rebuild is running/pending and the last result (`build/build_last.txt`).
- Optional: cap simultaneous heavy builds machine-wide (e.g. a counting lock of 2 slots for Stage A) only if measurements show 4 at once is slower than queuing; measure first (wall time and peak memory with 1, 2, 4 builds).

## Done when
- Four `session.py finish` calls started within a few seconds of each other each return in under ~10 s after their merge (no "waiting for another session's rebuild").
- Main's game then ends up built from the latest main HEAD (`buildstamp` says up to date), with at most two main rebuilds for the four merges.
- A rebuild that fails, or meets a running game, leaves main's previous game intact and playable, and the next finish or `session.py status` says so.
- Two worktree `build_game.py` runs at once both end `built` (no shared temp files).

## Depends on
- None (coordinate with [main-rebuild-race](/tasks/main-rebuild-race.md); one may absorb the other).
