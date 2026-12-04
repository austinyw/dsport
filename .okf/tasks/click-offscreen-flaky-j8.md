---
type: task
title: 'exit_side_effects and click_look: "click: the target is off screen" still happens at -j8'
description: 'The view has not reached the click point when the click step checks; seen again after click-scenarios-flaky-j4 was closed.'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T14:30:00Z
---

# click off screen still flaky

**Opened (agent, 2026-12-04):** from [harness-instance-cap](/tasks/harness-instance-cap.md)'s calibration.

## Context
- Quiet machine, `DS_GEMRB_SLOTS=8 harness.py --all -j 8`: exit_side_effects steps 1 and 7 `click: the target is off screen`, pos [1416, 408], mouse [776, 48], ticks 60, moved 1 (then "dialog did not start"); in another run click_look step 3, pos [3012, 3939], mouse [2372, 3579], ticks 60, moved 1. Both passed on rerun. Same class as [click-scenarios-flaky-j4](/tasks/click-scenarios-flaky-j4.md) (done) and the exit_side_effects part of [esc-menu-fullscreen-exit-flaky-j4](/tasks/esc-menu-fullscreen-exit-flaky-j4.md).
- "moved 1" after 60 ticks: the view moved once and stopped short, not a slow game.

## Approach
Read the click step's view-move code in DSHarness.py: after a move, re-check the view position and move again (until the point is on screen or a tick limit), instead of one move then a fixed tick wait.

## Done when
Three `--all -j 8` runs with no "target is off screen".
