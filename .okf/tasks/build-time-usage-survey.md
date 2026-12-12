---
type: task
title: 'Measure how often each build runs and how long it takes'
description: 'From existing logs, measure over the past week how often and how long the GemRB builds (full and incremental) and the game builds (Stage A and B, per worktree and on main) ran, to decide which build speedups are worth doing.'
status: draft
task_state: open
parent: gemrb-live-mcp
priority: 4
size: S
touches: [.okf/project/progress.md]
tags: [build, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T07:45:00Z
---

# Measure how often each build runs and how long it takes

## Why
User (2026-12-12): "is there anything we can do to speed gemrb's build up?" The answer rested on one timing (GemRB
`ship`: configure 18 s, build 125 s, install 3 s, from `gemrb-source-build.md`) and the guess that the game build
costs more in total. This survey decides whether
[gemrb-pr-shared-build-dir](/tasks/gemrb-pr-shared-build-dir.md) and
[ship-nogl-sdlvideo-only](/tasks/ship-nogl-sdlvideo-only.md) are worth doing, and how they compare with
[stage-a-last-good-seed](/tasks/stage-a-last-good-seed.md).

## Do
- Sources: `build/build_last.txt` and the `mainbuild` log on main, the worker logs (`work/worker-logs/summary.log`
  and per-run logs), `D:\Downloads\gemrb\gemrb-build\*.log` (`gemrb_build.py` writes one per build, with step
  times), and the build logs left in worktrees. Read only; write no new instrumentation unless a gap makes the answer
  impossible (then say which).
- Per kind (GemRB full, GemRB incremental, Stage A, Stage B; DS1 and DS2; worktree and main): runs per day and time
  per run. Total time per week per kind.
- Recommend: which speedup tasks to do, in which order, with the expected saving per week.

## Done when
The table and the recommendation are in this file; the two speedup tasks are set to open or rejected from it.
