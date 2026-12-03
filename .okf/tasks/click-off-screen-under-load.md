---
type: task
title: 'Harness click fails with "target is off screen" under -j4 load'
description: 'door_stuck and pickup_pile each failed once in --all -j4 on 2026-12-03 (passed on rerun) with "click: the target is off screen": the view had not reached the target when the click step aimed.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/pickup_pile.json]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T06:50:00Z
---

# Harness click fails with "target is off screen" under -j4 load

## Goal
A `click` step aims only once the view shows its target, so `door_stuck`, `pickup_pile` and `talk_click_serf` stop failing under `--all -j4`.

## Context
- Seen in [pc-stances-load-timeout](/tasks/pc-stances-load-timeout.md)'s `--all -j4` runs (2026-12-03), both passed alone on rerun:
  - `door_stuck` step 3: `click: the target is off screen`, who `[4107, 700]`, mouse `[3467, 340]`.
  - `pickup_pile` step 3: the same with who `[3189, 1944]`, mouse `[2549, 1584]`; step 5 then fails with `No current container!`.
- The mouse point is exactly 640,360 (the window centre) away from the target in both cases, so the click aimed before `MoveViewObject`/`MoveViewPoint` (DSHarness.py around line 1010) had moved the view.
- Same symptom as [talk-click-serf-flaky](/tasks/talk-click-serf-flaky.md) (open): one fix may cover both.

## Approach
- In the click step, wait (poll per tick, with a timeout) until the target is on screen before posting the click, instead of failing on the first check.

## Done when
Three `--all -j4` runs in a row with none of these click failures.

## Result (2026-12-03)
The failing `--all -j4` runs were on the pc-stances-load-timeout branch, which did not have 41ca970 (talk-click-serf-flaky). That commit already covers this: creature clicks get the 3 s centre settle, and an off-screen target is aimed again every tick until `aim_timeout` instead of failing at once. No harness change was needed. With 4 other workers running (8 GemRB processes), three `harness.py --all -j4 --retry 0` runs gave 121/121, 120/121 and 121/121, with no "off screen" event in any run. The one failure (run 2) was `pickup_pile` reaching its 60 s wall timeout after 7/7 expects passed: its click aimed at dx 0, dy 0, but each later step took 4 to 6 s under the load. Its `timeout` is now 120.
