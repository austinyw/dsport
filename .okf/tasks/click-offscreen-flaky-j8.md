---
type: task
title: 'exit_side_effects and click_look: "click: the target is off screen" still happens at -j8'
description: 'The view has not reached the click point when the click step checks; seen again after click-scenarios-flaky-j4 was closed.'
status: draft
task_state: done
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

## Result (2026-12-04, needs-user)
- **The premise was wrong.** `mouse` in the fail event is `GetAreaInfo()`'s PositionX/Y, the area point under the *mouse*, not the view ([gemrb-facts](/engine/gemrb-facts.md), GUI and GUIScript API). In both failures `pos - mouse` is exactly (640, 360) = half the 1280x720 window: the view *was* centred on the target, but the game's mouse sat at client (0,0). "moved 1" is the first aim tick alone: the mouse point never changed. That is SDL 2.0.22's `WM_MOUSELEAVE` garbage on the hidden desktop ([Building GemRB from source](/reference/gemrb-source-build.md), "No posted-message click sequence fixes it"; [harness-mouseleave-garbage](/tasks/harness-mouseleave-garbage.md)): every posted move (the `hover`) is followed by a leave that moves SDL's mouse to an uninitialised `POINT`.
- **Tried:** re-sending the `hover` from `Aim` (up to 3 times, 2 s apart, when the still mouse point was over a quarter screen from the target). Under the current load it did not help: click_look still failed ("off screen" after 3 re-hovers, mouse [2622, 3549]; another run aimed with dx/dy 300/300 from a garbage point and the dialog did not start). As the reference says, any posted move gets the garbage again, so the change was reverted (no code change in this task).
- **Could not verify anyway:** from 17:53 on 2026-12-04, every worktree's suite (5 workers) fails all mouse scenarios (`start_menu` "control is hidden", chargen_clicks, pause_save_*, store_*, the click scenarios), the heavy-load episode in [paranoia-gpu-usage](/tasks/paranoia-gpu-usage.md) and [harness-env-gui-failures](/tasks/harness-env-gui-failures.md). This run: 22 of ~131 failed twice; the run hit the 30 min limit.

## Question for the user
An aim that does not depend on the game's mouse needs the view position, which 0.9.5's GUIScript does not expose (`GetAreaInfo` returns only the mouse point). Proposed as [harness-aim-view-position](/tasks/harness-aim-view-position.md): add a view-position readout to the `ship` GemRB (an upstream-PR pair) or, without an engine change, assume the view is centred on the target once MoveViewPoint/MoveViewObject has run. Which, or leave the flake (it only happens when the garbage lands at the top left)?

## Done (user, 2026-12-06)
User choice: assume the view is centred on the target once MoveViewPoint/MoveViewObject has run. That is option 2 of [harness-aim-view-position](/tasks/harness-aim-view-position.md), already done (`DSHarness.ViewCentre`, `aim: view` / `topleft`; three `--all -j 8` runs with no "target is off screen"). The untested `view` path is [harness-aim-view-path-test](/tasks/harness-aim-view-path-test.md).
