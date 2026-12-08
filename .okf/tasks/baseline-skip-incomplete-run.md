---
type: task
title: 'mainbuild: no regression task from a killed (incomplete) baseline run'
description: 'A baseline run killed partway reports the scenarios it was running as failures; mainbuild compared them with the last full baseline and filed a P1 regression task for 10 scenarios that pass.'
status: draft
task_state: done
verify_none: 'mainbuild baseline bookkeeping; proven by mainbuild.py --selftest, no game or scenario change'
priority: 3
size: S
depends_on: []
touches: [tools/mainbuild.py]
tags: [tools, testing, baseline]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# mainbuild: no regression task from a killed (incomplete) baseline run

## Goal
An incomplete baseline (no `passed in` summary line) never files a `baseline-regression-*` task, and does not replace the last complete baseline as the one later regressions are compared against.

## Context
- [baseline-regression-2026-12-07-3](/tasks/baseline-regression-2026-12-07-3.md): the DS1 run was killed after 40/164 scenarios (exit -1); the scenarios running when GemRB was killed failed, and `report_regression` filed them as lost. All 10 pass on a fresh build.
- `run_baseline` (tools/mainbuild.py) already tells the case apart: `summary` falls back to `incomplete (killed?): ...` when no `passed in` line is printed. `report_regression(lay, prev, data)` runs anyway, and `prev = read_baseline(lay)` is then overwritten, so the next full run compares with the partial one.
- Likely shape: when the summary line is missing, log it, skip `report_regression`, and keep the previous complete baseline as the comparison base (e.g. compare against the last history entry whose summary has `passed in`). Consider queueing one retry of the baseline.

## Done when
A selftest (or unit check) shows: an incomplete run files no task; the next complete run compares against the last complete baseline, not the partial one; a complete run with a real loss still files the task.

## Result (Claude, 2026-12-07)
- `tools/mainbuild.py`: `complete(bl)` (summary has ` passed in `), `comparison_base(prev, last_complete)`; `run_baseline` compares with the previous baseline only if it completed, else with `build/baseline[-ds2].complete.json` (written after every complete run), else not at all; `report_regression` returns None for an incomplete run and logs why. Documented in task-workflow ("Killed baselines").
- `mainbuild.py --selftest`: ok. New cases: `complete()` on a full and a killed summary, six `comparison_base` cases, `report_regression` files nothing for a killed run that lost `b` and files a task (`verify: [b]`, temp dir) for a complete one. With `complete` forced to always-true (the old behaviour) the same selftest reports 6 failures.
- No retry is queued after a killed run: whatever killed it may still be running; `session.py rebuild` requeues by hand.
