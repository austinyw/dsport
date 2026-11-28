---
type: task
title: 'Faster builds'
description: 'Find where tools/build_game.py spends its time (a worktree build took 5 min 15 s on 2026-11-27; the docs say ~70 s) and speed it up.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/build_game.py]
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
