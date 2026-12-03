---
type: task
title: 'pickup_pile fails about one run in three: "No current container!"'
description: 'On ship-install pickup_pile ends 3/7 with RuntimeError "No current container!" at step 5 in roughly a third of runs, with or without the 2026-12-02 table changes.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [tests/scenarios/pickup_pile.json]
tags: [harness, flaky, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# pickup_pile fails about one run in three: "No current container!"

## Goal
`pickup_pile` passes every run on `ship-install`, or its timing dependency is written down and removed.

## Context
- Seen in [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md) (2026-12-02/03) on a worktree build with `ship-install`: full suite 105 pass, `pickup_pile` FAIL `expects 3/7`, step 5 `py: RuntimeError: No current container! (at <string>:1)`. Single reruns: FAIL, PASS, PASS, PASS, PASS, FAIL, across builds with and without `clastext.2da` and the `slottype.2da` `SAVEORDER` column, so neither change causes it (0.9.5 never reads `clastext`).
- Earlier notes call it flaky too ([harness-no-sound](/tasks/harness-no-sound.md), [Building GemRB from source](/reference/gemrb-source-build.md)). Step 5's Python runs before the pile's container window is current: likely a missing wait for the container to open.

## Done when
Ten runs in a row pass (`tools/harness.py pickup_pile`).
