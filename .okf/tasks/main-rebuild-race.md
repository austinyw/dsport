---
type: task
title: "Main's rebuild doubles Stage A output under concurrent sessions"
description: "finish's rebuild of main failed with a duplicate dialog state label: something writes main's work/ outside build/.rebuild.lock. Find it and make main's builds exclusive."
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/session.py, tools/build_game.py]
tags: [build, sessions, concurrency, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T14:00:00Z
---

# Main's rebuild doubles Stage A output under concurrent sessions

## Goal
`session.py finish worker-followups` (2026-12-01) merged, then main's rebuild (`build_game.py ab`) failed in Stage B: `work\ds1\merged\dlg\G0050304.d: duplicate state label usewith1202` (the usewith root written twice). Right after, `buildstamp.py` said `no Stage A output in dsport\work`. [Resume notes](/project/resume.md) record the same symptom from two sessions building in one `work/` (faster-builds, 2026-11-28). Rebuilds started by `finish` take `build/.rebuild.lock`, so another writer of main's `work/` is not taking it: a `build_game.py` run in the main checkout by hand or by a session, a worktree with `DS_WORK` pointing at main, or a lock that does not cover Stage A's clean step. With [unattended workers](/tasks/worker-supervisor.md) several finishes overlap far more often, so this will recur.

## Approach
- Find every writer of `paths.WORK` for the main checkout; have `build_game.py` itself take `build/.rebuild.lock` (exclusive, waiting) whenever it builds main, not only `finish`.
- Check that Stage A never appends to an existing merged `.d` (clean first, or write to a temp folder and rename).

## Done when
Two `build_game.py ab` runs started at once in the main checkout run one after the other and both end `built`; `finish` from two sessions at once leaves a good main build.
