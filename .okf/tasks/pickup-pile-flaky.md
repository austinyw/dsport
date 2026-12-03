---
type: task
title: 'pickup_pile fails about one run in three: "No current container!"'
description: 'On ship-install pickup_pile ends 3/7 with RuntimeError "No current container!" at step 5 in roughly a third of runs, with or without the 2026-12-02 table changes.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tests/scenarios/pickup_pile.json, gemrb/GUIScripts/darksun/DSHarness.py, .okf/testing/scenario-format.md]
tags: [harness, flaky, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# pickup_pile fails about one run in three: "No current container!"

## Goal
`pickup_pile` passes every run on `ship-install`, or its timing dependency is written down and removed.

**Result (2026-12-03):** the cause was the click, not the container: a point click ran `MoveViewPoint` (an action that can run late under load) and the driver clicked the window centre blind 600 ms later, so in slow runs it landed beside the pile and Player1 never walked there (failing shot: cursor ~120 px off the ring, party unmoved). A `"retry": 8000` on the `py` step alone still failed 1 of 10. Point clicks now go through `Aim` like creature clicks (mouse rests on the centre, the click is posted at centre + (point - area point under the mouse) once the view stands still near the point, or still at all after 3 s), and `py` steps take `"retry": ms`. 10/10 `pickup_pile` runs pass ([Scenario format](/testing/scenario-format.md)).

## Context
- Seen in [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md) (2026-12-02/03) on a worktree build with `ship-install`: full suite 105 pass, `pickup_pile` FAIL `expects 3/7`, step 5 `py: RuntimeError: No current container! (at <string>:1)`. Single reruns: FAIL, PASS, PASS, PASS, PASS, FAIL, across builds with and without `clastext.2da` and the `slottype.2da` `SAVEORDER` column, so neither change causes it (0.9.5 never reads `clastext`).
- Earlier notes call it flaky too ([harness-no-sound](/tasks/harness-no-sound.md), [Building GemRB from source](/reference/gemrb-source-build.md)). Step 5's Python runs before the pile's container window is current: likely a missing wait for the container to open.

## Done when
Ten runs in a row pass (`tools/harness.py pickup_pile`).
