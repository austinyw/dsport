---
type: task
title: 'Worktrees: prefer a partial Stage A while iterating'
description: 'A partial Stage A (named regions on top of the seeded src) takes ~1 min (DS1) / ~5 min (DS2) against ~18 / ~39 min for a full one, yet worktrees run full ab builds for most changes. Make iteration builds partial by default and keep one full build for the gate.'
status: draft
task_state: in-progress
priority: 2
size: M
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/session.py, AGENTS.md, .okf/project/task-workflow.md]
tags: [build, workflow]
verify_none: Build workflow; proof is build_times.py / worker-log numbers before and after, plus gate builds still being full.
---

# Worktrees: prefer a partial Stage A while iterating

**Opened (user, 2026-12-18)**, from the build-speed review.

## Numbers
- `tools/build_times.py` (2026-12-17): median full Stage A 1,088.6 s DS1 / 2,315.1 s DS2 (incl. pool wait); partial (`A-partial`, 1 worker, no pool) 68.9 s DS1 / 282.4 s DS2.
- [build-time-usage-survey](/tasks/build-time-usage-survey.md) (2026-12-12): worktrees ran ~52 `ab` builds a day, ~29 h/week, even though `start` seeds Stage A from main.

## Today
`build_game.py a <regions>` / `build_ds2.py a <regions>` build only those regions (`extract(regions)`, phase label `A-partial`); a partial without the start region starts at its entry. AGENTS.md/task-workflow say a one-region build is for iteration only and the gate needs the full build.

## Approach (suggested)
1. Find why worktrees build full: a touched Stage A input (`buildstamp.changed(..., 'a')`) forces `ab`. For a translator change, the regions worth rebuilding while iterating are the ones the task's scenarios load (their `area`/region), plus any the worker names.
2. Make the default iteration build in a worktree partial for those regions (e.g. `build_game.py a` with no regions in a worktree picks them from the claimed task's `verify:` scenarios, printing which; `--full` forces the whole build), and run partial builds without a pool slot when they are serial anyway.
3. Keep the gate honest: `session.py gate --build` / `harness.py --gate` still require a full Stage A (the receipt must not accept a partial src); say so where the build prints it.
4. Update AGENTS.md (Tests) and task-workflow so workers iterate partial and build full once before the gate.

## Done when
In a worktree, a translator change plus `build_game.py ab` (and the DS2 equivalent) builds only the task's scenario regions and says so; `--full` and the gate build everything; a gate on a partial src is refused. The Result gives full vs partial Stage A builds per worktree over the next day of workers (worker logs or `build_times.py`) against the numbers above.
