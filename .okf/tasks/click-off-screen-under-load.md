---
type: task
title: 'Harness click fails with "target is off screen" under -j4 load'
description: 'door_stuck and pickup_pile each failed once in --all -j4 on 2026-12-03 (passed on rerun) with "click: the target is off screen": the view had not reached the target when the click step aimed.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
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
