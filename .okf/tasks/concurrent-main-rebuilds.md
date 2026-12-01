---
type: task
title: 'Concurrent builds: finish must not queue on main''s rebuild'
description: 'Several sessions finishing at once each wait minutes on build/.rebuild.lock; let builds run side by side and coalesce main rebuilds so finish returns quickly.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/session.py, tools/build_game.py, tools/buildstamp.py, tools/paths.py]
tags: [workflow, build, sessions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T04:00:00Z
---

# Concurrent builds: finish must not queue on main's rebuild

## Goal
User request (2026-12-01): builds must be able to run at once. One build is short (~105 s), but when 4 sessions build at the same time they all wait on each other. After this task, `session.py finish` from several sessions at once returns within seconds of its merge, every session can keep building in its own worktree meanwhile, and main's game still ends up built from main's latest HEAD.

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
