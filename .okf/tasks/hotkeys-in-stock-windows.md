---
type: task
title: 'Keys work while the map or inventory window is open'
description: 'Pass keymap keys from the stock WIN_TOP windows (area map, inventory) on to GameControl, so I/M/C/W... switch windows without a click in the game view first.'
status: draft
task_state: proposed
parent: ui-hotkeys
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/DSHotkeys.py, tests/scenarios/ui_hotkeys.json]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T07:00:00Z
---

# Keys work while the map or inventory window is open

**Filed by** [ui-hotkeys](/tasks/ui-hotkeys.md) (2026-12-11).

**Why:** a keymap key runs only from GameControl (gemrb-facts "Which window gets a key press"). ui-hotkeys gave its own windows (DSSpellbook, DSRecord) `SetEventProxy(GUICommon.GameControl)`, so W/P/C work while they are open, but the stock `WIN_TOP` windows (GUIMA's map, GUIINV's inventory) take every key while in front: with the inventory open, M does nothing until the player clicks the game view (I closes it only through GUIINV's own window hotkey).

## Do
- Give each `WIN_TOP` window the GameControl event proxy when it opens (a wrapper around `GUICommonWindows.CreateTopWinLoader`'s result, or in `DSMapWindow.InitMapWindow` / darksun `GUIINV`), checking that text fields there (none expected) keep their keys.
- Scenario `ui_hotkeys`: with the inventory open, M opens the map (and I / M again close them).

## Done when
Every window key works with any UI-mix window in front, and the scenario passes.
