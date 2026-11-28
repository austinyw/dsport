---
type: task
title: 'Faster builds'
description: 'Find where tools/build_game.py spends its time (a worktree build took 5 min 15 s on 2026-11-27; the docs say ~70 s) and speed it up.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/build_game.py, tools/translate/core.py, tools/translate/dlgbuild.py, tools/translate/driver.py]
tags: [build, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Faster builds

## Goal
Builds are measurably faster, with times before and after, and the output byte-identical (or the differences explained).

## Context
- `tools/build_game.py`. A full worktree build on 2026-11-27 (read-orders-regression) took 5 min 15 s, while task-workflow says ~70 s. First find out whether that is a regression (build-size TIS dedup?), a cold cache in a fresh worktree, or disk contention from parallel sessions.
- Each worktree builds into its own `build/` (~1.5 GB) and `work/`.

## Approach
1. Time the stages (cProfile, or per-stage timers printed at the end).
2. Look for: work whose inputs did not change (cache by input hash, e.g. reuse the main checkout's converted art when its sources are unchanged), single-threaded stages that could use a process pool, rewrites of unchanged files.
3. Watch memory: a full build once peaked at 10.8 GB (resume.md), so parallel stages need a budget.

## Done when
Before/after times are recorded in the pipeline concept, the build output is unchanged, and the full suite passes.

## Depends on
- Nothing.

## Result (2026-11-27)
- Full worktree build 180 s -> ~105 s (Stage A 122 s -> 75 s); output byte-identical (13667 files hashed before/after). Details in [Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md).
- The 5 min 15 s run was the old 180 s cost plus disk contention from parallel sessions, not a regression.

## Lessons
- Profile before guessing: the time was in the dialog drain (re-simplifying simplified conditions, identical TooBig retries), not in art or I/O.
- A retry loop needs a "nothing would change" signal (`widen_moot`); otherwise it repeats the same expensive attempt.
- Check output with a hash tree of `work/` + `build/` before and after; it makes "byte-identical" a fact, not a hope.
