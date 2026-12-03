---
type: task
title: 'pickup_pile and talk_click_far_serf still fail under -j4 (pass on rerun)'
description: 'Both failed in a full -j4 run on 2026-12-03 and passed on the serial rerun, after pickup-pile-flaky and click-off-screen-under-load were closed.'
status: draft
task_state: open
priority: 7
size: S
depends_on: []
touches: [tools/harness.py]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# pickup_pile and talk_click_far_serf still fail under -j4 (pass on rerun)

## Goal
Both scenarios pass in a full `tools/harness.py --all -j4` run without a rerun.

## Context
- Seen in [creature-attack-sequence](/tasks/creature-attack-sequence.md) (2026-12-03): `121/121 passed in 530s (-j4)`, `flaky (failed in parallel, passed on rerun): pickup_pile, talk_click_far_serf`. The change there touched only creature animations (TYPE 21 G1/G2 files), not clicks or pickups.
- Earlier fixes: [pickup-pile-flaky](/tasks/pickup-pile-flaky.md), [click-off-screen-under-load](/tasks/click-off-screen-under-load.md) (both done). Both scenarios click; check whether the bigger creature BAMs (9 orientations, G2) changed load timing, and read the failing runs' reports under `build/harness/runs/`.

## Done when
Five consecutive `--all -j4` runs with neither scenario in the flaky list.
