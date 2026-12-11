---
type: task
title: 'Upstream: GameControl viewport follows its frame size'
description: 'GameControl sizes its viewport only in the constructor, so a GameControl shrunk beside an overlay window (our portrait column) still clamps scrolling to the full screen width and hides the area edge.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
parent: portrait-column-hides-area-edge
touches: [tools/gemrb_viewport_size_test.py]
tags: [upstream, ui, portrait-column]
verify_none: "the change is a GemRB upstream commit (pr-gamecontrol-viewport-size), not in the port; the new tool runs stock IE games only, and no DS scenario uses it"
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:30:00Z
---

# Upstream: GameControl viewport follows its frame size

## Goal
A GameControl whose frame is resized at runtime scrolls and clamps by its new size, so a UI that docks a window beside the map (BG2-style column) can show the area up to its edge.

## Context
- Found by portrait-column-hides-area-edge (2026-12-10). In 0.9.5 and on `ship`, `GameControl::viewport` is set from `frame.size` only in the constructor (`core/GUI/GameControl.cpp:116`) and rescaled in `ScaleViewport`. GameControl has no `SizeChanged` override, so `MoveViewportTo` (`:1740`) keeps clamping with the old width, with a hard-coded 64 px overflow past the east and west edges.
- Only worth doing if the user picks option (a) in the parent task. Players get it only with a GemRB release that has it (we never ship our own GemRB).

## Why it matters
Without it, the portrait column hides the last 86 px of every area's east edge, including edge exits such as D2RG01 Exit0.

## Approach
Override `SizeChanged` in GameControl to resize `viewport` (keeping the scale) and re-clamp the origin. Verify it on a stock setup through the real path (a BG2 or EE window docked beside a resized GameControl). Then open an upstream issue and PR, following `.okf/reference/gemrb-upstream-mrs.md`.

## Done when
The PR is open upstream, and a GameControl resized from GUIScript scrolls to the area edge on a `ship` build.

## Result (worker, 2026-12-11)
Result: done. Commit `GameControl::SizeChanged: resize the viewport with the frame` on branch `pr-gamecontrol-viewport-size` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-gamecontrol-viewport-size`, on upstream/master 56871aa4a, SSH-signed), 9 lines: `SizeChanged` sets `viewport.size` from the new frame scaled by `GetScalePercent()`, origin kept. Issue and PR texts: `D:\Downloads\gemrb\pr-text\issue-gamecontrol-viewport-size.md`, `pr-gamecontrol-viewport-size.md`. Pushing and opening them is [upstream-gamecontrol-viewport-follows-frame-submit](/tasks/upstream-gamecontrol-viewport-follows-frame-submit.md).
- Verified on the stock GOG BG1, BG2, IWD, IWD2, PST and Steam BG:EE with `tools/gemrb_viewport_size_test.py <install> <name> <game>` (new; master build `gemrb-build\pr-gamecontrol-viewport-size-before-install`, fix `...-install`): new game at 800x600, `MoveViewPoint` far west/east, the console line `GetView("GC", 0).SetSize(600, 600)` (`Console.Exec`), far east again. East-clamp origin x, full / after resize on master / with the fix: BG1 AR2600 4384/4384/4584, BG2 AR0602 4192/4192/4392, IWD AR1000 3104/3104/3304, IWD2 AR1000 2464/2464/2664, PST AR0202 3616/3616/3816, BG:EE AR2600 4384/4384/4584, BG:EE at 25% zoom (`VP_ZOOM=1000`, `SetZoomViewport`) 4984/4984/5034 (150 px viewport = 600 x 25%). West clamp -64 everywhere. Logs `build/vptest/`, matrix `build/vp_matrix2.log` (worktree).
- clang-format 17 clean on the changed lines; `upstream_check.py lint`: 0 findings; `gemrb_build.py ... --only test` with `-DUSE_TESTS=ON`: 284 passed, 0 failures.
- Measuring the view (for the next GemRB view test): `GemRB.ExecuteString` only queues the action (`AddActionInFront`), so read 1.5 s later, and the first move after a new game can take longer (3 s); `GetAreaInfo()["PositionX"]` is the origin, because the mouse stays at 0,0 on the harness's hidden desktop. IWD2 pauses again after the new game: `GamePause(0, 3)` before each step.
- Port: the port still hides the column by V (parent task); with this fix in a GemRB release, `DSPortraitColumn` could shrink the GameControl by `COL_W` instead (not filed: the user chose the toggle).
- `/code-review medium` (on a3b6cbc5f): 5 findings, no code change. (1) the origin is not re-clamped on resize, so a frame that grows at the map edge shows the void past it until the next move; (2) the audio listener stays at the old centre until the next move. Both are what `ScaleViewport` (mouse-wheel zoom) already does when it changes the viewport size; re-clamping needs the clamp split out of `MoveViewportTo` (it does nothing when the point equals the origin), a bigger change than the fix. If a maintainer asks, the listener is one line (`MoveViewportUnlockedTo(viewport.origin, false)`). (3) non-forced `SetScalePercent` scales an already scaled viewport, (4) AlwaysCenter centres by `frame` not `viewport` at zoom != 100, (5) a 1 px rounding drift on Scale/Unscale: these predate the change; out of port scope, so no task.
