---
type: task
title: 'Find why a GemRB window shrunk with SetSize draws its controls'' content off by ~29 px'
description: 'On GemRB 0.9.5 (ship-install) GUIINV window 9 shrunk from 278 to 203 px draws label/button texts and button images ~29 px left of the controls.'
status: draft
task_state: done
priority: 4
size: S
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py, .okf/reference/gemrb-reference.md, .okf/engine/esc-guard.md]
tags: [engine, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T05:30:00Z
sources:
  - id: pause-menu-text-centering
    resource: /tasks/pause-menu-text-centering.md
    title: 'Centre the pause menu''s label and button texts'
---

# Find why a GemRB window shrunk with SetSize draws its controls' content off by ~29 px

## Goal
Find the GemRB cause, and whether it is an upstream bug worth a fix (then file the upstream PR tasks), or a misuse on our side.

Result: expected behaviour. A GemRB Window is a ScrollView, so shrinking it below its controls' extent scrolls them all left. Fix on our side: move the controls to fit first ("Result" below).

## Context
- [pause-menu-text-centering](/tasks/pause-menu-text-centering.md) found it: `LoadWindow(9, "GUIINV")`, then `win.SetSize(203, 238)` and `win.SetPos(x + 37, y)`. GetPos/GetSize of the window and controls are right (window 538,241 203x238 at 1280x720; buttons at 23,130 156x24; a label at 20,50 163x24), the window background is drawn at the window's left edge, but every text is drawn ~29 px left of its control at any alignment (left, right, centre), and the BTNHOR button images moved too. With `SetSize(278, 238)` again the texts land right. DSPauseMenu now avoids `SetSize`.
- `Window::SizeChanged` calls `RecreateBuffer()`; `View::DrawBackground` and `Font::Print` look fine in the GemRB clone (`D:\Downloads\gemrb\gemrb`); the harness runs `gemrb-build\ship-install` (v0.9.5).

## Approach
A probe scenario (as in the parent task: build a label at a known x, shot) with SetSize only, SetPos only, and both in each order; then read `Window::RecreateBuffer` / control draw origin in the ship branch.

## Done when
The cause is written down (in this task or a concept), and either an upstream fix task exists or it is shown to be expected behaviour.

## Result (2026-12-03)
Expected GemRB behaviour, not an upstream bug; no upstream task filed. A `Window` is a `ScrollView` (`core/GUI/Window.h`). Its controls live in a content view sized to the union of their frames (`ScrollView::ContentView::ResizeToSubviews`, at least the window's size). When the window shrinks, `ContentView::SizeChanged` calls `ScrollDelta(newW - oldW)`, and `ScrollTo` clamps that to `newW - contentW`. The content view, with every control in it, is then scrolled left. The window's own background is drawn by the window, outside the content view, so it stays put. `GetPos` keeps reporting the unscrolled frames. Moving controls afterwards does not re-scroll.

GUIINV window 9 has the CHU text area at x 23, 231 wide (to x 254), and it counts even when hidden. `ResizeToSubviews` takes the union's width, not its right edge, so:
- with only the CHU controls (union 23..254), content width = 231, and `SetSize(203)` scrolls by 231 - 203 = 28: the ~29 px the parent task saw (its label was created after `SetSize`);
- with a label at x 0 created first, the union is 0..254, width 254, and the scroll is 51.

Probe (`build/probe_setsize.py`, scenarios made on the fly, not kept): the shift is `min(0, w - 254)` for widths 277/260/240/230/203/180, the same at 30 ms and 3 s after the resize, and the same in either `SetSize`/`SetPos` order. Growing (400) and shrinking back to 278 are fine. When the buttons are moved to x 23 and the text area to x 10, w 180 before `SetSize(203)`, nothing shifts. Upstream master has the same `ScrollView` code.

For us: to shrink a window, first move or shrink every control (hidden ones too) to fit. DSPauseMenu keeps 278 px and works. Its comment, `engine/esc-guard`, and `reference/gemrb-reference` ("Engine facts") now give the real cause.

FYI: the union-width-not-right-edge sizing is a small GemRB quirk. It makes a scrolled window unable to reach its last `bounds.x` px. It only matters for windows whose content overflows on purpose, so it isn't worth an upstream PR on its own.
