---
type: task
title: 'UI mix: drop the demo pause/M/C/I buttons from the message log'
description: 'The bottom panel still carries the GemRB demo four small buttons (pause, map, centre, inventory) beside the log; the menu column and the action bar now cover map, inventory and pause in DS art.'
status: draft
task_state: done
parent: ui-menu-buttons
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/DSDialogUI.py, gemrb/GUIScripts/darksun/DSMapWindow.py, gemrb/GUIScripts/darksun/DSHotkeys.py, gemrb/override/keymap.2da, gemrb/override/keymap.ini, tests/scenarios/ui_map_window.json, tests/scenarios/ui_hotkeys.json]
verify: [ui_map_window, ui_hotkeys, ui_menu_buttons, ui_action_bar, ds2_ui_action_bar]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:35:00Z
---

# UI mix: drop the demo pause/M/C/I buttons from the message log

Result (2026-12-12): `DSDialogUI._layout` hides MSGWIN controls 2-5 and the log runs to the scrollbar beside the action bar (shot `ui_menu_buttons_rest`: bottom panel = log + action bar only). Map and inventory stay on the menu column, pause on the action bar; "centre on the party" moved to a new keymap key **H** (`DSHotkeys.Center`, `SF_CENTERONACTOR`, in the K list). `DSMapWindow.Install` no longer rebinds MSGWIN 3; `ui_map_window` opens the map with `DSMENU` 0 and asserts the four demo buttons are hidden; `ui_hotkeys` presses H (13 keymap keys). DS1 runs: ui_map_window 4/4, ui_hotkeys 14/14, ui_menu_buttons 7/7, ui_action_bar 5/5 PASS.

## Goal
The bottom panel shows only the log and the action bar, as mockup A ([UI mix](/ideas/ui-mix.md) "Layout mockups").

## Context
`DSDialogUI._layout` still places MSGWIN controls 2-5 (the demo's pause animation, "M", "C", "I" in grey art) in a 2x2 grid left of the action bar (shot `ui_menu_buttons`). Since [ui-menu-buttons](/tasks/ui-menu-buttons.md) the menu column opens the map and inventory, and the action bar has pause. Only "C" (centre on the party) has no other button. `ui_map_window` presses MSGWIN 3 and `DSMapWindow.Install` rebinds it, so both move to the menu column's map button (`DSMENU` 0).

## Do
- Hide controls 2, 3 and 5 (or all four, with centre moved to a hotkey or the menu column), and let the log take their width.
- Point `ui_map_window` at `DSMENU` 0 and drop the MSGWIN 3 rebinding in `DSMapWindow.Install`.

## Done when
A shot shows the bottom panel without the demo buttons, and all scenarios pass.
