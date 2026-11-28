---
type: task
title: 'Harness dialog model drifts from the engine'
description: 'DSHarness evaluates dialog root/next-state triggers itself (RandomNum roots roll separately from the engine), so it can be on a different state than the engine and later choices land on the wrong page (the prisoner_free / usewith_creature flakes).'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/parallel-scenario-runs.md]
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/plain/dsrc.py]
tags: [harness, verification, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T15:20:00Z
---

# Harness dialog model drifts from the engine

## Goal
`prisoner_free` and `usewith_creature` pass every time, also at `harness.py --all -j6` (no reruns needed), because the harness follows the page the engine actually shows instead of predicting it.

**Result (2026-11-27):** following the engine is not possible from GUIScript (no dialog-state call; `QueryText` returns only the selected option on dialog pages; no RNG seed; the DT trace runs one choice late), so traced builds pin dialog `RandomNum` to the global DSRAND, which the harness sets (scenario `"random"`, default 1) and mirrors in its own evaluation ([Dialog path tracing](/testing/dialog-path-tracing.md)). Three `--all -j6 --retry 0` runs: 41/41 each (124-132 s). DLG total +2.4 MB.

## Context
- [Play-test harness](/testing/play-test-harness.md) "Parallel runs": the evidence. In a failed -j4 run of `usewith_creature` the engine's trace variable `DTG00503A3` went 2, 9002, 133004, 116001; in a passing run 2, 8002, 129004, 117003. So the engine was on different states than the harness's model, and the harness's "end" choice on s116 (trans 2) did not end the dialog. In a -j6 `prisoner_free` the harness took root s8 where sequential runs take s6.
- Main cause ([freed-prisoner-talk-delay](/tasks/freed-prisoner-talk-delay.md), 2026-11-27): G00503A3's greeting roots are picked by `RandomNum`; the engine and the harness's `Eval` roll separately. Seeding the random roots in the scenario would also work, but following the engine is the general fix.
- DSHarness picks the root with `Eval` of each root trigger when the window appears (`_Tick`, talk wait) and the next state from its own transition table (`Choose`). The engine evaluated those triggers earlier (at dialog start / on the choice), and area or creature scripts can change the variables in between; under load more script rounds run in that gap.
- The trace variable `DT<dlg>` (order index * 1000 + transition + 1) already tells which transition the engine ran.

## Approach
1. Read the engine's current state instead of guessing: check whether GemRB's GUIScript API exposes the dialog handler's current state index (e.g. via the message TextArea's select options or a small addition), or read the displayed NPC text and options and match them to a state of the dialog.
2. Failing that, verify after each step: compare `DT<dlg>` with the expected value right after the choice and re-sync the model (or emit a clear "engine took state X" fail instead of cascading errors).
3. Re-run `harness.py --all -j6 --retry 0` a few times.

## Done when
Three `-j6 --retry 0` full runs in a row with no dialog-state failures.

## Depends on
- [Run the scenario suite in parallel](/tasks/parallel-scenario-runs.md) (the `--all` runner used to reproduce it).
