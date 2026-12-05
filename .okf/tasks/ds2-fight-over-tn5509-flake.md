---
type: task
title: 'ds2_fight_over: "GN149 < 10 set TN5509 = 1" fails under harness --all --ds2 -j4'
description: 'ds2_fight_over failed 4 of 6 runs (first runs and reruns) in --all --ds2 on 2026-12-05 with the same game build that passed main baseline; only the TN5509 expect fails. Wait on the state instead of a fixed time.'
status: draft
task_state: done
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
- Cause: TN5509 is object 5509's trigger, not a flag. The death handler's resume tail sets it to 1 on the pass after the third death; on the next pass 5509's handler 1 (GPL 325@0x09e9) arms the GB02T reinforcement timers and sets it to 2, and once GB02T0 runs out handler 2 sets it back to 0 and spawns a hulk (GN149 9 -> 10). A `--record` run showed `TN5509 ?->1`, `1->2` two passes later, `2->0` after S3243077. Under -j4 load the expect ran after the 1 -> 2 step.
- Fix: wait on and check `GlobalGT("TN5509","GLOBAL",0)` instead of `= 1`. (An earlier try that moved the check after S3243077 failed 6/6: by then the timer had reset it to 0.)
- Result: ds2_fight_over passed in three consecutive `harness.py --all --ds2` runs (2026-12-05); after merging main, the final run is 17/18 with only ds2_journal_end failing, which also fails in main's baseline ([ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md)).
