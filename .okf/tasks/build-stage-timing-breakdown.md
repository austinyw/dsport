---
type: task
title: 'Measure Stage A and B subphases and report durable per-game timings.'
description: 'Measure Stage A and B subphases and report durable per-game timings.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 1
size: S
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/buildslots.py]
verify_none: build timing is tooling, which no harness scenario can show; build_times.py --selftest covers it and real DS1 and DS2 builds wrote their phases (Result)
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Measure Stage A and B subphases and report durable per-game timings.

## Result (2026-12-17)
- `tools/buildslots.py` times the phases of each Stage A and B (`stage_start`, `phase`, `stage_done`). A completed stage
  prints a `timing:` line and appends one JSON line to main's `work/build-times.jsonl`, shared by all worktrees. A
  failed stage logs nothing; a Stage A with a region list is logged as `A-partial`.
- `tools/build_times.py [--game] [--stage] [--last N] [--workers N] [--tree]` prints median, share, min, max and newest
  seconds per phase for each game and stage. `--selftest` passes.
- First builds, one each, with other sessions building at the same time:

| Stage | Workers | Total s | Largest phases (s) |
|---|---|---|---|
| DS1 A | 8 | 626.5 | scripts 393.7, dialogs 77.7, ui-art 65.5, instances 31.2 |
| DS1 B | 1 | 134.7 | dialogs 62.7, areas 21.0, assets 17.5, scripts 12.9 |
| DS2 A | 1 (commit cap) | 4603.0 | scripts 3620.9, dialogs 827.5, instances 47.0 |
| DS2 B | 3 | 59.1 | dialogs 21.4, merge 12.8, check-anims 6.9 |

- `scripts` (`bafbuild.translate_inits` and the item replies) is the largest Stage A phase in both games: 63 % and 79 %.
- The build output is unchanged: both games' Stage A `src` is byte-identical to main's (5,989 and 8,214 files).
- Not covered: the worker count is the pool's; phases outside a pool are serial in every build. `pool-wait` was 0 in all
  four builds, so only the selftest has exercised a non-zero wait.
- D: filled up during the check and the first DS2 Stage B failed on it; rerun after deleting this worktree's own
  `merged` folders. Follow-up: [build-disk-space-preflight](/tasks/build-disk-space-preflight.md).
