---
type: task
title: 'Drag-select draws a frozen box in the wrong place after scrolling'
description: 'After the view is scrolled away and back, a click-and-drag on the map draws the whole selection rectangle at once, somewhere other than under the mouse, and it does not follow the mouse; zooming changes how it misbehaves. Diagnose and fix (no Zoom Lock).'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py, tests/scenarios]
tags: [ui, input, selection]
reads: [.okf/engine/gemrb-facts.md]
verify: [drag_select_box, ui_portrait_column, ui_menu_buttons, ui_hotkeys, ui_window_ids, ds2_ui_portrait_column, ds2_portrait_column_hide]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T23:30:00Z
---

# Drag-select draws a frozen box in the wrong place after scrolling

## Goal
Click-and-drag on the area map draws the selection rectangle from the press point to the mouse, follows the mouse while the button is held, and selects the PCs inside it, after any scrolling and at any zoom level.

## Context
- User report (2026-12-12, installed DS1, `darksun-ds1-play.cfg` 1280x720 windowed, released GemRB 0.9.5): after moving the view away and back to the party, press-and-drag puts the box in the wrong area. Once the button is pressed the whole rectangle is drawn at once, static, and moving the mouse does not change it. Zooming (the mouse wheel zooms in 0.9.5) makes it act differently.
- **User decision: no Zoom Lock.** Do not set the `Zoom Lock` var (or any other way of turning off wheel zoom) as the fix; zoom stays.
- 0.9.5 code (`git -C D:\Downloads\gemrb\gemrb show v0.9.5:gemrb/core/GUI/GameControl.cpp`): the press stores `gameClickPoint = ConvertPointFromScreen(pos) + viewport.origin` (:2181); `OnMouseDrag` only sets `isSelectionRect` (:1573); the box is `RegionFromPoints(GameMousePos(), gameClickPoint)` (:2678) drawn minus `viewport.origin` (:623). `GameMousePos()` uses `screenMousePos`, which only `OnGlobalMouseMove` updates (:1677, :1699). A box that never follows the mouse means `screenMousePos` (or the drawn origin) is stale during the drag: check whether our always-open portrait column window, its event proxy to GameControl (`DSPortraitColumn.Open`, facts line on keymap keys), or edge scrolling stops the global mouse-move from reaching GameControl.
- At zoom != 100 `ConvertPointFromScreen` (:2924) scales the raw screen point and skips `View::ConvertPointFromScreen`, i.e. ignores the frame's screen offset; check whether any DS window shifts GameControl's frame.
- Check the same on `ship` and upstream master: if the bug is in the engine, the fix is upstream (we never ship our own GemRB, see AGENTS.md); if our GUIScripts cause it, fix them.

## Approach
1. Reproduce on the hidden desktop with the harness: load a save with the party on screen, scroll the view away and back (edge or keys), then synthesize press, several moves and release; capture shots mid-drag and log `screenMousePos`/`gameClickPoint` (or the selection result). Repeat at zoom 100 and one other level, and with the portrait column closed to isolate it.
2. Compare with a stock IE game on the same 0.9.5 binary to tell an engine bug from a port bug.
3. Fix in our scripts, or file the upstream work per `.okf/reference/gemrb-upstream-mrs.md`.

## Done when
A harness scenario scrolls away and back, drags a box over two PCs at 100% and at another zoom level, and passes: the box follows the mouse (mid-drag shots) and exactly those PCs end up selected. It fails on today's main.

## Result
Result: fixed in our scripts, not the engine. Cause: the always-open portrait column (and the DS menu column once clicked) is the front window, so it gets every key; its `SetEventProxy(GameControl)` passes key presses on (`Window::OnKeyPress`) but `Window::OnKeyRelease` drops releases. After an arrow-key scroll GameControl kept `scrollKeysActive`: the view kept scrolling and `OnGlobalMouseMove` ignored the mouse, so `screenMousePos` froze and the drag box was drawn from the press point to a stale mouse point, static (probe: a 200 px mouse move read 288 px with the view drifting; on main's game the scenario reads the same area point at x 440 and 640). Fix: `DSUIMix.KeySink` puts a 0x0 button with the proxy in PORTWIN, PORTTAB and DSMENU and keeps it focused (re-focused after clicks), so presses and releases both reach GameControl (`View::KeyPress/KeyRelease`). New scenario `drag_select_box` (arrow scroll away, MoveViewPoint back, drag over PCs 1-2 at 100 % and at 90 % after two wheel notches; mid-drag and end readings of the mouse's area point plus shots; exactly PCs 1 and 2 selected): `--prove` main FAIL, branch PASS. Harness: `DSHarness.QueueRaw` (raw SDL pushes for py steps), arrow keys, `wheel`. The engine gap (proxy drops key releases; stock Container.py has the same pattern) is noted in gemrb-facts; the port no longer needs an upstream change.
