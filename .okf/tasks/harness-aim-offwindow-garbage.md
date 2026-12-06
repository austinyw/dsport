---
type: task
title: 'Harness: SDL leave garbage off the game window edge-scrolls the view and aimed clicks miss'
description: 'With mouse_garbage [-390, -390] (off the 720 px window) SDL clamps the leave motion to the top edge, the view edge-scrolls to y 0 and the click misses; the leave shift of harness-aim-real-cursor does not cover it.'
status: draft
task_state: proposed
parent: harness-aim-real-cursor
priority: 4
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T03:30:00Z
---

# Harness: leave garbage off the window edge-scrolls the view

**Opened (agent, 2026-12-06):** found in harness-aim-real-cursor.

## What happened
- `harness_aim_garbage` with `"mouse_garbage": [-390, -390]` (the 2026-12-05 offset; the client point (250, -30) is above a 1280x720 window) failed "dialog did not start": click event `aim: view`, `raw: [2622, 0]`, `moved: 12`. The garbage was clamped to the top edge and GemRB edge-scrolled the view to the map's top, so the aim's estimate (a centred view) was wrong too. The suite scenario uses [-390, -300] (in the window) instead.
- The real 2026-12-05 events had `raw: [2622, 3549]` and `moved: 1` for the same offset: no clamp, no scroll. So the real garbage was not simulated exactly. Why the real off-window point was not clamped is open.

## Ideas (untested)
- Keep the view still while aiming: `GemRB.GameControlSetScreenFlags(1, 2)` (SF_ALWAYSCENTER) during the aim, or a `MoveViewPoint` after the scroll (see the pitfalls.md entry on fog / top-left shots).
- In `place` (tools/harness.py), when a hover's `leave` would be off the window, move the window by the clamped amount.

## Done when
- `harness_aim_garbage` passes with `[-390, -390]` too (or a second scenario with that offset passes).
