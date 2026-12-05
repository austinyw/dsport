---
type: task
title: 'Harness aim: read the view position instead of the area point under the mouse'
description: 'Aim() measures the target against GetAreaInfo()''s mouse point, which SDL''s WM_MOUSELEAVE garbage moves on the hidden desktop ("target is off screen" with the view centred). Aim from the view position instead.'
status: draft
task_state: done
parent: click-offscreen-flaky-j8
priority: 5
size: M
depends_on: []
verify: [click_look, talk_click_serf, pickup_pile, click_use_creature, ds2_tapestry]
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

## Result (2026-12-04)
- **Option 2 taken** (no engine change; the task was promoted without a choice and `touches` lists no engine file). `harness.py` puts `area_sizes` (ARE -> WED overlay 0 tiles x 64, the same as `TileMap::GetMapSize`) into scenario.json. `DSHarness.ViewCentre` clamps the target the way `GameControl::MoveViewportTo` (0.9.5) does: 64 px past the left and right edges, 50 + the message window height past the bottom. GUIScript cannot read that height (DS2: 156 px; the first DS2 suite run failed `ds2_intr_first_visit` twice when it was taken as 0), so by the bottom edge a mouse y anywhere from the estimate down to the target counts as good, and its difference is learnt as the height. For a centred click (`settle` set), `Aim` compares the mouse point with that estimate. Within 96 px it uses the mouse point and keeps the difference as an offset. Farther away it waits for `settle`, then aims from the estimate plus the offset. `center: false` clicks still aim from the mouse alone. Follow-up: [harness-aim-view-path-test](/tasks/harness-aim-view-path-test.md). The `click` event now carries `aim` (`mouse` / `view`) and `est`.
- **Estimate checked:** in runs 2 and 3, all 52 clicks with an estimate had a mouse point exactly on it (offset 0, 0). So the clamp and centring match the engine, and the fallback aims at the same point a good hover reads.
- **Runs** (`--all -j 8`): run 1 133/133. Run 2 132/133: `place_effect` failed on "in-sight trigger not armed before". That scenario has no clicks, and the failure is the open [place-effect-tl32-preset](/tasks/place-effect-tl32-preset.md); `creature_spell_pick` was flaky and passed on rerun. Run 3 133/133. No run reported "target is off screen". The garbage did not hit a centred click in these runs, so the `view` path has not been exercised in the suite yet (its point was checked against the 52 good readings above).
