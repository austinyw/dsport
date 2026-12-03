---
type: task
title: 'Fullscreen and switching fullscreen/windowed'
description: 'The game runs fullscreen, and switching between fullscreen and windowed keeps the display, GUI and mouse working.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/upstream-fullscreen-window-size.md, /tasks/upstream-fullscreen-cursor.md, /tasks/cfg-gui-enhancements.md, /tasks/main-build-stale.md, /tasks/upstream-fullscreen-window-position.md]
touches: [tests/scenarios/fullscreen_toggle.json]
tags: [display]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Fullscreen and switching fullscreen/windowed

## Goal
`Fullscreen=1` works at the desktop resolution (including ultrawide), and toggling at run time does not break rendering, window placement, mouse coordinates or the cursor, in the area view and with a dialog or menu open.

**Result (2026-11-28):** works with stock GemRB, nothing to change in our files. Ctrl+F toggles (GemRB hotkey); SDL2 fullscreen is borderless desktop fullscreen, so the 1024x768 screen is scaled to the monitor's height and pillarboxed (4:3 on 5120x1440; using the full width is [widescreen](/tasks/widescreen.md) / [ultrawide](/tasks/ultrawide.md)). Scenario `fullscreen_toggle` toggles in the area, in a dialog and in the inventory, then clicks the statue and follows its dialog: passes. Seen on the hidden desktop: each fullscreen->windowed round trip shrinks the window by 16x14 px (the picture scales with it, clicks still hit); a GemRB/SDL behaviour we cannot fix without changing GemRB. Clicks while fullscreen can't be tested by the harness ([Play-test harness](/testing/play-test-harness.md)). Needs the user's check below.

## User's recheck (2026-12-03, later): done
- On `test-fullscreen-both-install` (0.9.5 + cursor, size and place fixes), started by `D:\Downloads\gemrb\pr-text\fullscreen-recheck.ps1`: the harness in manual mode on `items_inventory` (party starts with a long sword, chain armour, arrows and a chatkcha), on a game build made with `DS_GEMRB` set to that install. Needed because the build's cfg pins `PluginsPath`: with only `DS_GEMRB` set, the harness refuses the build as stale, and with `--stale-ok` it would load `ship-install`'s plugins (without the fixes, which live in `SDLVideo.dll`).
- Step 4: "works" (dragging an item after toggling with the inventory open).
- Step 5: "placing and sizing is correct" after each return to windowed.
- All six steps now pass. Next: [ship-fullscreen-fixes](/tasks/ship-fullscreen-fixes.md).

## User's check (2026-12-03, on `test-fullscreen-both-install`)
- Steps 1-3 and 6 pass: starts fullscreen, clicks land in both modes, dialog replies work after toggling, the cursor stays where it was.
- Step 4 not done: no character had items. The user wants to do it for real (not counted as covered by the harness). Before the recheck, give them a way to have an item in the inventory: a save with items, or the GemRB console/cheat that creates one; write the exact steps into the check below.
- Step 5: the window keeps its size, but "it also moves the same few pixels down and to the right" each switch (the WindowBlinds 8x4 px drift the size fix left alone). Filed as [upstream-fullscreen-window-position](/tasks/upstream-fullscreen-window-position.md); this task waits for it.
- Recheck after that: steps 4 and 5 only.

## Result (2026-12-03): build with both fixes ready, waiting on your check
- The dependencies are done, but both fixes live on separate branches and `ship-install` (the GemRB that main's build uses) is still plain 0.9.5. So I made one GemRB with both: branch `test-fullscreen-both` in `D:\Downloads\gemrb\gemrb-wt\test-fullscreen-both` = 0.9.5 `b33f0e727` + cursor backport `b0c070ef0` (cherry-pick of `8d96e16b4`) + window-size backport `bad1e9381` (cherry-pick of `62fa9af33`; the only conflict was the two header members, kept both). Both signed. Installed at `D:\Downloads\gemrb\gemrb-build\test-fullscreen-both-install`.
- Scenario `fullscreen_toggle` on it (worktree build, `DS_GEMRB` set, `run.log` loads that install's plugins): PASS. The windowed shot after the toggles is 1280x720 (it was 1200x650 before the window-size fix); the fullscreen shots are 5120x1440.
- To run the check below on this build, in a PowerShell window: `& D:\Downloads\gemrb\pr-text\fullscreen-check.ps1`. It copies main's `build\darksun-ds1.cfg` to `darksun-ds1-fscheck.cfg` with this install's paths and `Fullscreen=1`, and starts the game from the install folder. Your saves are shared with the normal cfg.
- Once you confirm it works, [ship-fullscreen-fixes](/tasks/ship-fullscreen-fixes.md) puts the two fixes on `ship` so the normal build has them.

## User's check (2026-12-01, 5120x1440, on a stale build: see [main-build-stale](/tasks/main-build-stale.md))
- Starting fullscreen and switching are smooth, except: the cursor ends up far to the side after a switch in either direction and the view scrolls for seconds ([upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md), [cfg-gui-enhancements](/tasks/cfg-gui-enhancements.md)).
- The window shrinks on each return to windowed: "unacceptable. It will need to be fixed." ([upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md)).
- Clicking an inventory item crashed the game; "couldn't move". Cause: the stale build (missing `DSP<w>` panels broke the message box). On a fresh build the item pickup works in the harness. Both need rechecking on the fresh build.
- Redo the check below once the dependencies are done.

## Check for the user (on your monitor)
1. Run `& D:\Downloads\gemrb\pr-text\fullscreen-check.ps1` (starts fullscreen on the build with both fixes): it fills the screen height with black bars left/right, the cursor is where the mouse is.
2. In an area, press Ctrl+F a few times: windowed and back. Click to walk, click a creature to talk: clicks land where you point, in both modes.
3. With a dialog open, Ctrl+F twice, pick a reply by clicking it.
4. With the inventory open, Ctrl+F twice, drag an item.
5. Does the window keep its size and its place after each return to windowed? (Both should now: the place fix is in `test-fullscreen-both-install` since 2026-12-03.)
6. After each switch, is the cursor where it was over the game (or in the centre if it was on a black bar), with no long scrolling?

## Context
- The cfg writes `Fullscreen=0`. No options menu in the darksun GUIScripts (the pause menu has Resume / Main menu / Exit game).
- Related: [widescreen](/tasks/widescreen.md), [ultrawide](/tasks/ultrawide.md).

## Done when
Starting fullscreen and repeated toggling work (user check on their monitor: `needs-user`).

## Depends on
- Nothing.
