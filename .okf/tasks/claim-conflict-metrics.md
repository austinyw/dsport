---
type: task
title: 'Report claim waits, merge conflicts and re-gate cost per day'
description: 'A small report from summary.log, the claims file history and worker logs: how long ready tasks waited on overlapping claims, how many finishes hit a conflict, and what resolving and re-gating cost (minutes, $). Gives claims-allow-overlap its before/after numbers.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/conflict_report.py, tools/session.py, .okf/project/task-workflow.md]
tags: [workflow, automation]
verify_none: Report tool; proof is its --selftest and one real run's numbers in the Result.
---

# Report claim waits, merge conflicts and re-gate cost per day

**Opened (user, 2026-12-18)** with [claims-allow-overlap](/tasks/claims-allow-overlap.md): the trade between waiting for a file and resolving a conflict should be measured, not guessed.

## Do
1. Make sure the data exists: `session.py` logs each claim refusal for overlap (slug, holder, paths, time) and each overlapping claim once claims-allow-overlap lands (`SHARED`); `finish` already logs `REFUSED conflict <file>` to `summary.log`. Add only what is missing (e.g. refusal lines, which `summary.log` has none of today: `touches files held by` appears 0 times, since workers skip a blocked task silently).
2. `tools/conflict_report.py [--days N]`: per day, ready-task minutes blocked by an overlapping claim (by task and holder), finishes refused for a conflict (by file), and for those tasks the minutes and $ from the refusal to the final finish (summary.log `DONE` / `SPEND` lines). Keep the output short.
3. Confirm the first real overlapping pair since [claims-allow-overlap](/tasks/claims-allow-overlap.md) (likely stage-b-no-pool-slot with ds1-intro-playback on `tools/build_game.py`): both claimed together (`SHARED` in the start output), both merged after one gate each (`GATE ... main merged into the branch` in the later one's gate log). If not, file what broke.
4. Run it for the days available now (the baseline) and put the table in the Result; link it from task-workflow's Claims section.

## Done when
`conflict_report.py --selftest` passes, and the Result has the baseline table (conflicts and their cost are in the logs now; blocked minutes from the day the logging lands).
