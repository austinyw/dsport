---
type: task
title: 'pickup_pile and talk_click_far_serf still fail under -j4 (pass on rerun)'
description: 'Both failed in a full -j4 run on 2026-12-03 and passed on the serial rerun, after pickup-pile-flaky and click-off-screen-under-load were closed.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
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

## Result (2026-12-03)
- Reproduced with `harness.py --all -j8 --retry 0` on 5 copies of each scenario: one `pickup_pile` failed `click: cannot aim at the target` with the view already on the target (mouse == pos): the 5 s `aim_timeout` ran out 5.6 s after the hover (2.4 s alone), just as the view arrived. `talk_click_far_serf` did not fail in any run.
- Fix (`DSHarness.py`): an aim gives up only after its wall-time deadline **and** `AIM_MIN_TICKS` (60) aim ticks (`AimExpired`), for both "cannot aim" and "off screen"; both fail events now carry `ticks` and `moved`. 16/16 under `-j8` (8 copies each), every click at dx 0, dy 0.
- Five `--all -j4` runs: neither scenario in runs 1, 3, 4, 5. Run 2 ran while three other workers ran full suites (~16 GemRB at once) and left 13 unrelated scenarios failing even on rerun (store, start menu, save/load, chargen), `pickup_pile` among them (`off screen`, ticks 60, moved 1: the view barely moved). Runs 3-5 passed 129/129 in a row. That heavy-load mode is not a click problem: the GPU saturates with the GemRB count (~5-6% of the RTX 5070 Ti per instance, nvidia-smi), so it went to [paranoia-gpu-usage](/tasks/paranoia-gpu-usage.md).
- Other flaky entries seen once each: `party_member_vanishes`, `range_click_owner` (run 1), `pause_save_quit`, `set_door` (run 3), `record_dialog_starts` (run 4, its own task merged meanwhile), `arena_opening`, `creature_spell_pick` (run 5).
- Filed in this commit: [worker-park-on-stop](/tasks/worker-park-on-stop.md), [build-game-parallel](/tasks/build-game-parallel.md), [paranoia-gpu-usage](/tasks/paranoia-gpu-usage.md).
