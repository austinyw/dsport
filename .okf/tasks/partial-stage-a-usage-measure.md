---
type: task
title: 'Measure worktree Stage A builds after partial-by-default'
description: 'worktree-partial-stage-a made a worktree''s a/ab build only its task''s scenario regions. Count full vs partial Stage A builds per worktree and their time over a day of workers, against the 2026-12-17 numbers.'
status: draft
task_state: in-progress
parent: worktree-partial-stage-a
priority: 3
wait_runs: 30
wait_since: '2026-12-18 15:58:10'
size: S
depends_on: []
touches: []
tags: [build, workflow]
verify_none: Measurement only.
---

# Measure worktree Stage A builds after partial-by-default

**Found by** [worktree-partial-stage-a](/tasks/worktree-partial-stage-a.md) (2026-12-18): its "Done when" asks for these numbers over the next day of workers, which no session can wait for.

## Before (from the parent)
- `tools/build_times.py` (2026-12-17): median full Stage A 1,088.6 s DS1 / 2,315.1 s DS2 (incl. pool wait); partial (`A-partial`) 68.9 s DS1 / 282.4 s DS2.
- [build-time-usage-survey](/tasks/build-time-usage-survey.md) (2026-12-12): worktrees ran ~52 `ab` builds a day, ~29 h/week.
- Parent's own run (2026-12-18): DS1 `ab` partial of region 27: Stage A 42.8 s serial (48.7 s with a 2-worker pool, same output), Stage B 4.2 s.

## Do
After a full day of workers on main with the parent merged: `tools/build_times.py --stage A` and `--stage A-partial` per worktree (`--tree`), counting gate builds (`ab --full` from `session.py gate`) apart from iteration builds. Report full vs partial count and hours per day against the numbers above, and how many partial runs were followed by a full rebuild for a fail that came from the partial ([partial-stage-a-cross-region](/tasks/partial-stage-a-cross-region.md)).
