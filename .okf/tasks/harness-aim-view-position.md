---
type: task
title: 'Harness aim: read the view position instead of the area point under the mouse'
description: 'Aim() measures the target against GetAreaInfo()''s mouse point, which SDL''s WM_MOUSELEAVE garbage moves on the hidden desktop ("target is off screen" with the view centred). Aim from the view position instead.'
status: draft
task_state: proposed
parent: click-offscreen-flaky-j8
priority: 5
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T21:00:00Z
---

# Harness aim from the view position

**Opened (agent, 2026-12-04):** from [click-offscreen-flaky-j8](/tasks/click-offscreen-flaky-j8.md), waiting on the user's choice there.

## Context
- `Aim` in DSHarness.py rests the mouse on the window centre (`hover`) and takes `GetAreaInfo()` PositionX/Y as the area point at the centre. On the hidden desktop every posted move is followed by SDL 2.0.22's `WM_MOUSELEAVE` garbage ([Building GemRB from source](/reference/gemrb-source-build.md)), so that point can be the window's top left: the click step then reports "target is off screen" (pos - mouse = half the window) although the view is centred. Re-sending the hover does not help (tried in the parent).
- The click itself is right whatever the garbage: `post_click` posts move and down back to back, so only the aim's reference point is wrong.

## Options
1. Add a view-position readout to GUIScript in the `ship` GemRB (e.g. `GetAreaInfo` also returning the viewport origin), as an upstream-PR task pair ([gemrb-upstream-mrs](/reference/gemrb-upstream-mrs.md)). Port code must still work on released GemRB: fall back to the mouse point when the key is missing.
2. No engine change: once MoveViewPoint / MoveViewObject has run (the action queue is empty), assume the view centre is the target, clamped to the area's edges (area size from the ARE / search map), and send the click with dx/dy from that.

## Done when
Three `--all -j 8` runs on a quiet machine with no "target is off screen".
