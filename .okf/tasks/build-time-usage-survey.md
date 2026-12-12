---
type: task
title: 'Measure how often each build runs and how long it takes'
description: 'From existing logs, measure over the past week how often and how long the GemRB builds (full and incremental) and the game builds (Stage A and B, per worktree and on main) ran, to decide which build speedups are worth doing.'
status: draft
task_state: done
parent: gemrb-live-mcp
priority: 4
size: S
touches: [.okf/project/progress.md]
verify_none: survey of existing logs; no game file, tool or scenario changes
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

## Result (2026-12-12)
Result: Stage A is ~85 % of ~78 h/week of game builds; GemRB builds take ~1.8 h/week, so both GemRB speedup tasks are rejected and stage-a-last-good-seed goes first.

Sources (read only): main's `build/rebuild.log` (2026-12-01..12, 12 days: every main build and baseline with its
`built ... in N s`), the 1,406 worker stream logs `work/worker-logs/*.jsonl` (11 days; each foreground build
timed from its tool_result timestamp, background builds counted only; GemRB step times from `gemrb_build.py`'s
`<step> ok (Ns)` lines), and `work/build-pool.log` (only since 2026-12-11 22:54, half its `release` lines missing,
so used for contention only). Parsers were throwaway scripts in the worktree's `build/`. Gap: worktree background
builds carry no duration, so they are priced at the foreground median of the same kind.

| Kind | Where | Runs/day | Time/run (median) | Hours/week |
|---|---|---|---|---|
| DS1 `ab` (Stage A+B) | main | 25.2 | 331 s (mean 494) | 24.2 |
| DS2 `ab` | main | 10.1 | 400 s (mean 586) | 11.5 |
| DS1 / DS2 `b` (Stage B only) | main | 3.9 / 2.1 | 26 s / 104 s | 0.2 / 0.5 |
| DS1 / DS2 suite baseline | main | 10.8 / 5.9 | 838 s / 311 s | 21.3 / 4.1 |
| DS1 `ab` | worktrees | 30.3 | 254 s | 15.0 |
| DS2 `ab` | worktrees | 21.8 | 325 s | 13.8 |
| DS2 `a` | worktrees | 5.5 | 273 s | 2.9 |
| DS1 / DS2 `b` | worktrees | 20.9 / 6.2 | 40 s / 136 s | 1.6 / 1.6 |
| `session.py gate --build` | worktrees | 40.0 | 91 s | 7.1 |
| GemRB full (configure + build + install) | worktrees, `gemrb-build` | ~5.6 | 13 + ~120 + 14 s | ~1.6 |
| GemRB incremental (build + install) | same | ~4.5 | ~15 + 14 s | ~0.2 |

Totals per week: game builds on main ~36 h, game builds in worktrees ~42 h, suite baselines ~25 h, GemRB ~1.8 h
(configure 0.3 h + build 2.4 h + install 0.5 h over 11 days from 112 timed GemRB builds). Stage A is the cost:
every `ab` row is ~85-90 % Stage A (Stage B alone 26-136 s), and under pool contention DS2 Stage A held a slot
1,258-1,554 s (4 spans in `build-pool.log`, against 400 s median uncontended). Main already coalesces: 1,102 merges
in 12 days gave 349 DS1 builds.

Recommendation, in order:
1. [stage-a-last-good-seed](/tasks/stage-a-last-good-seed.md) (P2, already open): worktrees ran ~52 `ab` a day
   although `start` seeds Stage A. If even half become `b`, that saves ~12-14 h/week of build time and most of the
   pool contention that stretches DS2 Stage A to 25 min.
2. Then, if still needed, main's Stage A on tools changes (24 h + 11.5 h/week) and the DS1 baseline (21 h/week)
   are the next largest items; no task filed: both already run in the background and coalesce.
3. [gemrb-pr-shared-build-dir](/tasks/gemrb-pr-shared-build-dir.md): rejected. All GemRB builds together take
   ~1.8 h/week (~2 % of build time); a shared folder would save at most the ~1.3 h/week of full rebuilds, at the
   cost of MSBuild timestamp traps.
4. [ship-nogl-sdlvideo-only](/tasks/ship-nogl-sdlvideo-only.md): rejected. `ship-nogl` is built about once in
   the period (one `ship-nogl.log`, 2026-12-11); the saving is a couple of minutes a week.
