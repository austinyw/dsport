---
type: task
title: 'Fullscreen and switching fullscreen/windowed'
description: 'The game runs fullscreen, and switching between fullscreen and windowed keeps the display, GUI and mouse working.'
status: draft
task_state: open
priority: 2
size: S
depends_on: [/tasks/upstream-fullscreen-window-size.md, /tasks/upstream-fullscreen-cursor.md, /tasks/cfg-gui-enhancements.md, /tasks/main-build-stale.md]
touches: [gemrb/GUIScripts/darksun/, tools/build_game.py, tests/scenarios/fullscreen_toggle.json]
tags: [display]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Fullscreen and switching fullscreen/windowed

## Goal
`Fullscreen=1` works at the desktop resolution (including ultrawide), and toggling at run time does not break rendering, window placement, mouse coordinates or the cursor, in the area view and with a dialog or menu open.

**Result (2026-11-28):** works with stock GemRB, nothing to change in our files. Ctrl+F toggles (GemRB hotkey); SDL2 fullscreen is borderless desktop fullscreen, so the 1024x768 screen is scaled to the monitor's height and pillarboxed (4:3 on 5120x1440; using the full width is [widescreen](/tasks/widescreen.md) / [ultrawide](/tasks/ultrawide.md)). Scenario `fullscreen_toggle` toggles in the area, in a dialog and in the inventory, then clicks the statue and follows its dialog: passes. Seen on the hidden desktop: each fullscreen->windowed round trip shrinks the window by 16x14 px (the picture scales with it, clicks still hit); a GemRB/SDL behaviour we cannot fix without changing GemRB. Clicks while fullscreen can't be tested by the harness ([Play-test harness](/testing/play-test-harness.md)). Needs the user's check below.

## User's check (2026-12-01, 5120x1440, on a stale build: see [main-build-stale](/tasks/main-build-stale.md))
- Starting fullscreen and switching are smooth, except: the cursor ends up far to the side after a switch in either direction and the view scrolls for seconds ([upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md), [cfg-gui-enhancements](/tasks/cfg-gui-enhancements.md)).
- The window shrinks on each return to windowed: "unacceptable. It will need to be fixed." ([upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md)).
- Clicking an inventory item crashed the game; "couldn't move". Cause: the stale build (missing `DSP<w>` panels broke the message box). On a fresh build the item pickup works in the harness. Both need rechecking on the fresh build.
- Redo the check below once the dependencies are done.

## Check for the user (on your monitor)
1. In `build/darksun-ds1.cfg` (or the cfg you play with) set `Fullscreen=1`, start the game: it fills the screen height with black bars left/right, the cursor is where the mouse is.
2. In an area, press Ctrl+F a few times: windowed and back. Click to walk, click a creature to talk: clicks land where you point, in both modes.
3. With a dialog open, Ctrl+F twice, pick a reply by clicking it.
4. With the inventory open, Ctrl+F twice, drag an item.
5. Does the window get smaller after each return to windowed (seen on the test desktop)? Tell me if so, and whether it bothers you.

## Context
- The cfg writes `Fullscreen=0`. No options menu in the darksun GUIScripts (the pause menu has Resume / Main menu / Exit game).
- Related: [widescreen](/tasks/widescreen.md), [ultrawide](/tasks/ultrawide.md).

## Done when
Starting fullscreen and repeated toggling work (user check on their monitor: `needs-user`).

## Depends on
- Nothing.
