---
type: task
title: "Main's rebuild doubles Stage A output under concurrent sessions"
description: "Every build of main fails: Stage A writes the usewith state of object 1202 into G0050304.d twice (duplicate state label). Fix the regression; also make main's builds exclusive."
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/build_game.py, tools/buildlock.py, tools/session.py, tools/workers.py]
tags: [build, sessions, concurrency, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T14:00:00Z
---

# Main's rebuild doubles Stage A output under concurrent sessions

**Result (2026-12-01):** it is a race after all. At 3e77889 a lone Stage A writes `usewith1202` into `G0050304.d` once and `build_game.py ab` ends `built` (no dialog is listed twice, also not by case), so the 03:43 doubling needed a second writer of main's `work/` (several finishes and worker sessions overlapped 03:39-03:53). Fix: `tools/buildlock.py` holds `WORK/.build.lock` (exclusive, waiting, reentrant, msvcrt/fcntl, dropped by the OS when the process dies) around every `build_game.py` stage and around `a`+`b` as one run, so any build sharing a `work/` (manual, `finish`'s rebuild, `install.py`, `DS_WORK` pointing elsewhere) waits its turn. `write_usewith_dialogs` dedupes dialog names by case and raises naming the file if the state is already there. Verified: two `build_game.py ab` started 3 s apart in one worktree ran one after the other: the second printed `waiting for another build using ...`, started Stage A only after the first ended `built`, and wrote `usewith1202` once; it was then killed with its parent shell (session teardown), so its own `built` line was not seen. Also (user request mid-task): `workers.py` sets `CLAUDE_HEADLESS_WORKER=1` so headless sessions do not ding. Not tested: two real `finish` calls at once (they already serialise on `build/.rebuild.lock`; the new lock covers the other writers).

## Update (2026-12-01): not a race, a regression
The race theory below is wrong for this failure. With nothing else building, `finish`'s locked rebuild (03:43) wrote `usewith1202` twice into `work/ds1/src/dlg/G0050304.d` itself (Stage A), so every build of main fails in Stage B and main's game stays stale until this is fixed. `bafbuild.write_usewith_dialogs` inserts the usewith state into each dialog in `dialogs` by read-modify-write, so the same file is processed twice for object 1202: suspect one dialog named in two cases (Windows treats them as one file) or two names for one file, from a recent translator change (cb597c9 range-placed-object, a5748db g1570001-forks; bisect in a worktree, a Stage A build is enough). Fix it, and make `write_usewith_dialogs` (or dsrc) refuse to insert a state label twice with a clear error naming both sources. The concurrent-writer issue (a manual `build_game.py` in main does not take `build/.rebuild.lock`) is still real but secondary: do it here too if small, else split it off.

## Goal
`session.py finish worker-followups` (2026-12-01) merged, then main's rebuild (`build_game.py ab`) failed in Stage B: `work\ds1\merged\dlg\G0050304.d: duplicate state label usewith1202` (the usewith root written twice). Right after, `buildstamp.py` said `no Stage A output in dsport\work`. [Resume notes](/project/resume.md) record the same symptom from two sessions building in one `work/` (faster-builds, 2026-11-28). Rebuilds started by `finish` take `build/.rebuild.lock`, so another writer of main's `work/` is not taking it: a `build_game.py` run in the main checkout by hand or by a session, a worktree with `DS_WORK` pointing at main, or a lock that does not cover Stage A's clean step. With [unattended workers](/tasks/worker-supervisor.md) several finishes overlap far more often, so this will recur.

## Approach
- Find every writer of `paths.WORK` for the main checkout; have `build_game.py` itself take `build/.rebuild.lock` (exclusive, waiting) whenever it builds main, not only `finish`.
- Check that Stage A never appends to an existing merged `.d` (clean first, or write to a temp folder and rename).

## Done when
Two `build_game.py ab` runs started at once in the main checkout run one after the other and both end `built`; `finish` from two sessions at once leaves a good main build.
