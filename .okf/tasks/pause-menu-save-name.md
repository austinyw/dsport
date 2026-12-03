---
type: task
title: 'Let the player name a save from the pause menu'
description: 'Pause menu Save game uses a generated "Save N" name; give the player a text field (GUIScripts cannot create a TextEdit: needs a CHU window with one, or a GemRB CreateView change).'
status: draft
task_state: in-progress
priority: 4
size: M
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T05:00:00Z
sources:
  - id: pause-menu-save-quit
    resource: /tasks/pause-menu-save-quit.md
    title: 'Save game and quit to menu from the pause menu'
---

# Let the player name a save from the pause menu

## Goal
The pause menu's Save game ([pause-menu-save-quit](/tasks/pause-menu-save-quit.md)) saves at once under "Save N" (the first unused N). Let the player type a name, and offer overwriting an existing save, as GUISAVE does.

## Context
- GemRB master's `GemRB.CreateView` (GUIScript.cpp) builds buttons, labels, text areas, scroll bars and maps, but no TextEdit. So a name field needs either a CHU window that has an edit control (look for one in the demo's or the port's CHU files) or an upstream CreateView change ([upstream PR workflow](/reference/gemrb-upstream-mrs.md)).
- `DSPauseMenu.SaveGame` / `NextSaveName` are the places to change. `pause_save_quit` checks `_state["last_save"]`.

## Done when
A scenario types a name in the pause menu's save view, saves, and the start menu's load view lists that name.
