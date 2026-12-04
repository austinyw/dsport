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
- Seen in [record-dialog-starts-parallel-flake](/tasks/record-dialog-starts-parallel-flake.md) (2026-12-03): `record_dialog_starts` failed twice in heavy `--all` runs (other sessions running `--all` too; 115/127 and 120/127 passed in parallel) because its creature click on DS318 posted with the view not centred (`click` event `dx 234, dy 234` and `dx 252, dy 252`, both equal: the view still on its way) and missed, so the dialog never started. Aim settles on "view still for a tick", which a stalled frame can fake. A third time (final run 3, only flake of a 127/127 run) the click posted centred (`dx 0, dy 0`) and still no dialog started: the posted click itself was lost or ignored.
- Seen in [creature-attack-sequence](/tasks/creature-attack-sequence.md) (2026-12-03): `121/121 passed in 530s (-j4)`, `flaky (failed in parallel, passed on rerun): pickup_pile, talk_click_far_serf`. The change there touched only creature animations (TYPE 21 G1/G2 files), not clicks or pickups.
- Earlier fixes: [pickup-pile-flaky](/tasks/pickup-pile-flaky.md), [click-off-screen-under-load](/tasks/click-off-screen-under-load.md) (both done). Both scenarios click; check whether the bigger creature BAMs (9 orientations, G2) changed load timing, and read the failing runs' reports under `build/harness/runs/`.

## Done when
Five consecutive `--all -j4` runs with none of these scenarios (pickup_pile, talk_click_far_serf, record_dialog_starts) in the flaky list.
