---
type: task
title: 'Measure worktree Stage A builds after partial-by-default'
description: 'worktree-partial-stage-a made a worktree''s a/ab build only its task''s scenario regions. Count full vs partial Stage A builds per worktree and their time over a day of workers, against the 2026-12-17 numbers.'
status: draft
task_state: done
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

## Result (2026-12-19)
Measured over 9.4 h of workers, not a full day (the user stopped them): from the parent's merge (2026-12-18 15:58, first row 16:10) to 2026-12-19 01:32. Multiply by 2.56 for per-day figures. Players notice nothing: this is build timing only.

Source: `work/build-times.jsonl`. A row is a **gate** build when its tree matches the slug on line 1 of a `work/worker-logs/w*-gate.log` and its time falls in that log's window (file-name start to mtime + 5 s); otherwise **iteration**, or **main** for tree `dsport`.

| Stage A | runs (DS1/DS2) | h incl. pool wait | of which pool wait h |
|---|---|---|---|
| full, gate | 37 (23/14) | 25.5 | 11.1 |
| full, iteration | 28 (13/15) | 22.3 | 8.6 |
| full, main | 8 (4/4) | 7.7 | 2.4 |
| partial, iteration | 24 (15/9) | 3.0 | 0 |
| partial, gate (until ~20:40, then the gate refused partials) | 3 (0/3) | 0.1 | 0 |

Per day (x2.56): ~166 full Stage A runs (~142 h) vs ~69 partial (~8 h). Before: ~52 `ab` builds a day, ~29 h/week (build-time-usage-survey, all full).

Medians: full 1,964.7 s DS1 / 3,354.2 s DS2 (569 / 2,243 s without pool wait); partial 54.8 s DS1 / 456.9 s DS2. On 2026-12-17: full 1,088.6 / 2,315.1 s, partial 68.9 / 282.4 s. The full runs got slower mostly from pool wait (more parallel workers sharing the pool).

Findings:
- Iteration builds still went full for two reasons: (a) the task had no scenario of that game in `verify:` yet (e.g. "no ds1 scenario in sprite3d-grime-default's verify"); (b) sessions ran `ab --full` by hand after the gate built a partial and refused it (ds2-translator-gaps, ds2-walker-facing-rest, ds2-createcreature-copy-names; ~2.2 h together).
- Partial runs followed by a full rebuild for a fail that came from the partial: 1 likely (ds-exit-walk-in-build: DS1 partial 19:04, DS1 full 19:35). partial-stage-a-cross-region ran 3 DS1 fulls on purpose as its own work. The gate's "rebuilding Stage A ... --full" line appears in none of the 38 gate logs.
- New cost: an iteration partial after a gate replaces the full `work/<game>/src`, so the next gate round builds full again (range-mirror-native-nto: DS2 full at the 22:00 gate, partial at 00:19; ds2-partial-scripts-phase: full 21:30 gate, partial 21:37, full again 23:06 gate, 56 min). Filed [partial-after-gate-rebuilds-full](/tasks/partial-after-gate-rebuilds-full.md).
- The gate/iteration/full-reason split needed log and transcript matching; filed [build-times-full-reason](/tasks/build-times-full-reason.md) so the next measurement is one `build_times.py` call.
