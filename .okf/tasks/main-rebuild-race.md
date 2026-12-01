---
type: task
title: "Main's rebuild doubles Stage A output under concurrent sessions"
description: "Every build of main fails: Stage A writes the usewith state of object 1202 into G0050304.d twice (duplicate state label). Fix the regression; also make main's builds exclusive."
status: draft
task_state: open
priority: 1
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/build_game.py, tools/session.py]
tags: [build, sessions, concurrency, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T14:00:00Z
---

# Main's rebuild doubles Stage A output under concurrent sessions

## Update (2026-12-01): not a race, a regression
The race theory below is wrong for this failure. With nothing else building, `finish`'s locked rebuild (03:43) wrote `usewith1202` twice into `work/ds1/src/dlg/G0050304.d` itself (Stage A), so every build of main fails in Stage B and main's game stays stale until this is fixed. `bafbuild.write_usewith_dialogs` inserts the usewith state into each dialog in `dialogs` by read-modify-write, so the same file is processed twice for object 1202: suspect one dialog named in two cases (Windows treats them as one file) or two names for one file, from a recent translator change (cb597c9 range-placed-object, a5748db g1570001-forks; bisect in a worktree, a Stage A build is enough). Fix it, and make `write_usewith_dialogs` (or dsrc) refuse to insert a state label twice with a clear error naming both sources. The concurrent-writer issue (a manual `build_game.py` in main does not take `build/.rebuild.lock`) is still real but secondary: do it here too if small, else split it off.

## Goal
`session.py finish worker-followups` (2026-12-01) merged, then main's rebuild (`build_game.py ab`) failed in Stage B: `work\ds1\merged\dlg\G0050304.d: duplicate state label usewith1202` (the usewith root written twice). Right after, `buildstamp.py` said `no Stage A output in dsport\work`. [Resume notes](/project/resume.md) record the same symptom from two sessions building in one `work/` (faster-builds, 2026-11-28). Rebuilds started by `finish` take `build/.rebuild.lock`, so another writer of main's `work/` is not taking it: a `build_game.py` run in the main checkout by hand or by a session, a worktree with `DS_WORK` pointing at main, or a lock that does not cover Stage A's clean step. With [unattended workers](/tasks/worker-supervisor.md) several finishes overlap far more often, so this will recur.

## Approach
- Find every writer of `paths.WORK` for the main checkout; have `build_game.py` itself take `build/.rebuild.lock` (exclusive, waiting) whenever it builds main, not only `finish`.
- Check that Stage A never appends to an existing merged `.d` (clean first, or write to a temp folder and rename).

## Done when
Two `build_game.py ab` runs started at once in the main checkout run one after the other and both end `built`; `finish` from two sessions at once leaves a good main build.
