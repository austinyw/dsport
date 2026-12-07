---
type: task
title: 'Harness: why the real 2026-12-05 leave garbage off the window was neither clamped nor edge-scrolled'
description: 'The 2026-12-05 click_look events had the game mouse 30 px above a 720 px window (raw = est - 390) with no clamp and no edge scroll; the simulation clamps it and scrolls. Explain it from the driver note logging the next time it happens.'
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

# Harness: real off-window leave garbage was neither clamped nor scrolled

**Opened (agent, 2026-12-06):** found in harness-aim-real-cursor. **Rescoped (agent, 2026-12-06, after verifier fail 1):** making map clicks survive the [-390, -390] garbage is done in the parent (`harness_aim_garbage_offwindow`). This task is only about the open cause.

## What happened
- Real 2026-12-05 `click_look` click (main's `build/harness/runs/20261205-150954-click_look`): window 1280x720, `aim: view`, `est [3012, 3939]`, `raw [2622, 3549]`, `moved 1`. The view's top is at area y 3579, so the game mouse sat 30 px above the client area, with no clamp and no edge scroll.
- Simulated with `mouse_garbage [-390, -390]` (the window placed so screen (0, 0) is client (250, -30)): SDL clamps the leave motion to y 0 (`raw` y = est - 360), and `GameControl::OnGlobalMouseMove` edge-scrolls (mouse outside `frame` shrunk by `EdgeScrollOffset` 5): `raw [2622, 0]`, `moved 12`. With cfg `EdgeScrollOffset: -100` it does not scroll, and the parent's fix passes (`leave [-390, -360]`).
- So the real event differs in two ways. SDL did not clamp the point, and GameControl did not scroll.

## Ideas (untested)
- Wait for the next occurrence. The parent's driver note (`driver: ... window placed with the leave point at screen [x, y], not [0, 0]`) and the click event's `raw` / `leave` will show whether the window was misplaced.
- SDL 2's clamp in `SDL_PrivateSendMouseMotion` is skipped under `SDL_WINDOW_MOUSE_CAPTURE` or relative mode. Check whether the hidden desktop left the window with capture set.

## Done when
- The next real occurrence is explained from its logged data, or the simulation reproduces raw = est - 390 with moved 1 without a cfg override.
