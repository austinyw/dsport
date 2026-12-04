---
type: task
title: 'record_dialog_starts fails under harness --all -j4 (ordered=False for the real click)'
description: 'The real click on DS318 records dialog_open ordered=False when four games run at once; alone it passes.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/record_dialog_starts.json]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:05:00Z
---

# record_dialog_starts fails under harness --all -j4

## Goal
`record_dialog_starts` passes under `tools/harness.py --all` as it does alone.

**Result (2026-12-03):** two causes. (1) `PollOrders` ran on a 1 ms timer, which GemRB's `Timer` (fire date = now + interval, set after the call, compared next frame with a time read right after the timers) can skip frames with; a talk leaves the PC busy only 1-2 frames, and a reproduced failure showed the PC never seen busy after the click (`frames: 65`). Now a 0 ms timer, which fires every frame. (2) `ordered` now counts frames, not seconds (`ORDER_KEEP` = 15 frames; `dialog_open` gains `frames`): the frame before the dialog took 0.08 s alone. The scenario's assert also prints frames/busy. In the three final `--all` runs (two with other sessions' `--all` running too) `ordered` was never wrong; the scenario still failed in parallel twice (passed on rerun) because its DS318 click missed and no dialog started, the click-under-load flake tracked in [click-scenarios-flaky-j4](/tasks/click-scenarios-flaky-j4.md).

## Context
- Seen in store-service-screens (2026-12-03): `--all` failed it twice (the run and its rerun, both in parallel): step 8 `dialog_open who/ordered: [('DS318', False), ('DS318', False)]`; the first (clicked) dialog should be `True`. Run alone right after, it passed.
- [harness-script-dialog-start](/tasks/harness-script-dialog-start.md): `ordered` means the speaking PC had an action queued within 0.5 s before the dialog started (`DSHarness.PollOrders`, every frame). Under load a frame can take long enough that the window misses the queued action.

## Approach
1. Reproduce with `--all` or several copies in parallel; log the time between the order and DialogStarted.
2. Measure the window in game ticks rather than wall time, or record the order when it is queued (not by polling).

## Done when
`record_dialog_starts` passes in three `--all` runs.
