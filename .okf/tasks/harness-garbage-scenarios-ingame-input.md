---
type: task
title: 'Harness: mouse_garbage scenarios no longer test anything under in-game input'
description: 'With in-game input the driver posts no Windows messages, so mouse_garbage and the topleft garbage never happen: harness_aim_garbage and harness_aim_garbage_offwindow pass with aim: mouse. Pin them to "input": "window", or make the in-game input simulate the leave garbage.'
status: draft
task_state: done
parent: harness-aim-view-path-test
priority: 6
size: S
depends_on: []
touches: [tools/harness.py, .okf/testing/play-test-harness.md]
verify: [harness_aim_garbage, harness_aim_garbage_offwindow]
tags: [harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T11:45:00Z
---

# Garbage scenarios under in-game input

**Opened (agent, 2026-12-10):** from [harness-aim-view-path-test](/tasks/harness-aim-view-path-test.md).

## Why
`harness_aim_garbage` and `harness_aim_garbage_offwindow` guard the driver's window shift by the click's `leave` (harness-aim-real-cursor). Since harness-input-in-game, DSHarness pushes SDL events itself on dummy-video runs. The play-test-harness doc says the "aim's garbage fallbacks simply never fire", so these scenarios pass without exercising anything. A regression in the `leave` shift would go unseen until a hidden-desktop run needs it.

## Context
- `harness.py` `ingame_input` / `video_mode`: a scenario's `"input": "window"` keeps the hidden desktop.
- `harness_aim_view` (this parent) covers the `view` branch deterministically with `"aim": "view"`. It does not cover the window shift.
- Checked 2026-12-10: `harness_aim_garbage` ran with `video dummy (no step needs the window, input in game)` and passed, and its click event was `aim: mouse`, raw = est = [3012, 3939], no `leave`.

## Done when
The garbage scenarios fail when the `leave` shift is removed again, or they are retired with the reason recorded.

## Result
**Result (agent, 2026-12-12):** pinned, not retired. `harness.ingame_input` now returns window input for any scenario with `mouse_garbage` (`'mouse_garbage tests the driver'`), so both scenarios run on the hidden desktop through the driver without a per-scenario key. Checked on the worktree's DS1 build: both PASS with `video hidden (step 'click' needs the window)` and click events `aim: view`, `leave [-390, -300]` / `[-390, -360]` (before: `aim: mouse`, no `leave`). With the shift removed (`lv = (0, 0)` in `place`) both FAIL `dialog did not start` at step 4. Doc note in play-test-harness.md (in-game input paragraph).
