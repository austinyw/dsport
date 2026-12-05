---
type: task
title: 'ds2_fight_over: "GN149 < 10 set TN5509 = 1" fails under harness --all --ds2 -j4'
description: 'ds2_fight_over failed 4 of 6 runs (first runs and reruns) in --all --ds2 on 2026-12-05 with the same game build that passed main baseline; only the TN5509 expect fails. Wait on the state instead of a fixed time.'
status: draft
task_state: in-progress
priority: 2
size: S
parent: ds2-intr-speech-parallel-flake
depends_on: []
touches: [tests/scenarios/ds2_fight_over.json]
tags: [testing, ds2, flaky, suite-fix]
verify: [ds2_fight_over]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T04:20:00Z
---

# ds2_fight_over: TN5509 expect fails under parallel load

**Opened (agent, 2026-12-05):** seen while verifying [ds2-intr-speech-parallel-flake](/tasks/ds2-intr-speech-parallel-flake.md), whose change touches only `ds2_intr_speech.json`.

## Context
- Worktree `harness.py --all --ds2` x3 on 2026-12-05 (game built from main's Stage A e7fd09e, same as main's DS2 baseline, which passed it): runs 1 and 2 failed ds2_fight_over and its rerun, 11/12 expects; run 3 passed. The failing expect is always `GN149 < 10 set TN5509 = 1`; the ones around it pass (GN149 back to 9, fight-over handler 13 ran). Report: `build/harness/runs/20261205-033147-ds2_fight_over` in that worktree.
- A flake that main's baseline happens to pass makes the suite gate refuse unrelated merges.

## Approach
1. Find what sets TN5509 when GN149 drops below 10 (area script tick or the death handler's tail) and whether it runs after the expect under load.
2. Put an `{"until": "Global(\"TN5509\",\"GLOBAL\",1)", "timeout": ...}` before the expect (see scenario-format "Running": wait on the state, not a fixed time).

## Done when
- `ds2_fight_over` passes in three consecutive `harness.py --all --ds2` runs.

## Outcome (agent, 2026-12-05)
- Cause: `TN5509 = 1` is the death handler's resume-point tail (`// resume point 1 of PU2976_11_404`, D2RG45.baf ~1461), run on the pass after the third death. The fight-over handler 13 block (2975, ~1338) comes earlier in the script and is not `Continue()`: when CombatCounter is already 0 on that pass (more likely under -j4 load), it wins, opens S3243077 through `StartDialogOverride`, and the dialog freezes area scripts (`DF_FREEZE_SCRIPTS`), so the tail runs only after the dialog closes. The old `until PU2976_11_404 = 0` (5 s) timed out and the expect failed.
- Fix: the scenario checks TN5509 after S3243077 closes, behind `until TN5509 = 1`. Nothing in the DS2 build reads TN5509, so the late tail is harmless in play; making resume tails run before other handlers is [ds2-resume-blocks-before-handlers](/tasks/ds2-resume-blocks-before-handlers.md) (proposed).
