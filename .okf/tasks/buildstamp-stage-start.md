---
type: task
title: 'Build stamp taken at the start of a stage, not the end'
description: 'buildstamp.write_a/write_b hash the sources on disk when a stage ends; a merge that lands mid-build is stamped as built, so main''s stale build reads "fresh" and session.py finish skips the rebuild.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/buildstamp.py, tools/build_game.py]
tags: [build, workflow, sessions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:30:00Z
---

# Build stamp taken at the start of a stage, not the end

## Goal
A build's stamp names the sources it was actually built from, so a merge during a build leaves main's build STALE and the next check rebuilds it.

Result (2026-12-01): `buildstamp.snapshot()` is taken at the top of `build_game.py` before the translator imports and written by `write_a(SOURCES)` / `write_b(SOURCES)`. Tested in the worktree: editing `tools/translate/actions.py` during Stage A left `buildstamp.py` printing `STALE: tools changed since Stage A ... -> rebuild: build_game.py ab`; reverted, `build fresh`. `session.py finish` already rechecks `stale()` after waiting for another rebuild; this merge changes `build_game.py`, so finish rebuilds main A+B, which also picks up range-placed-object.

## Context
- Seen 2026-12-01: `range-placed-object` merged into main at ~03:17 while another session's `finish` was rebuilding main (started before the merge). Our `finish` waited for that rebuild, then printed "main build is up to date"; `buildstamp.py` says "build fresh", yet `work/ds1/src/todo/todo_rgn1D.txt` (03:16) still lists the lever TODOs that the merge fixed. Main's game lacks range-placed-object until rebuilt.
- Cause: `build_game.py` calls `buildstamp.write_a()` after Stage A (line ~249) and `write_b()` after Stage B (~353); both hash the files on disk at that moment (`buildstamp.current()`), not the ones the stage read. Python had already imported the translator.
- [Task workflow](/project/task-workflow.md) "Main's game is rebuilt on finish".

## Approach
Take `current()` when the stage starts (before its imports run), keep it, and write that snapshot at the end (`write_a(snapshot)` / `write_b(snapshot)`). Then `stale()` sees the files that changed during the build. Check `session.py finish`'s wait-for-other-rebuild path rechecks staleness after the wait (it should, once the stamp is honest).

## Done when
Changing a file under `tools/translate/` while Stage A runs leaves `buildstamp.py` printing STALE after the build; main is rebuilt and its D1RG1D todo no longer lists `RANGE(gname[5], name(-2177))`.
