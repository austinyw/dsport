---
type: task
title: 'Let the player name a save from the pause menu'
description: 'Pause menu Save game uses a generated "Save N" name; give the player a text field (GUIScripts cannot create a TextEdit: needs a CHU window with one, or a GemRB CreateView change).'
status: draft
task_state: done
priority: 4
size: M
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py, gemrb/GUIScripts/darksun/DSEscGuard.py, gemrb/GUIScripts/darksun/DSHarness.py, tools/savenameui.py, gemrb/override/dssave.chu, gemrb/override/dssavwin.png, tests/scenarios/pause_save_name.json, tests/scenarios/pause_save_quit.json, tests/scenarios/widescreen.json]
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

**Result (2026-12-03):** Save game opens a generated one-window CHU (`dssave.chu`, `tools/savenameui.py`) with a TextEdit prefilled "Save N", a New save / Overwrites that save hint and Cancel / Save; the harness's `type` step now works in game steps too. `pause_save_name` types "Kai camp", overwrites it, cancels, and loads it from the start menu (details in [Esc guard](/engine/esc-guard.md)).

## Context
- GemRB master's `GemRB.CreateView` (GUIScript.cpp) builds buttons, labels, text areas, scroll bars and maps, but no TextEdit. So a name field needs either a CHU window that has an edit control (look for one in the demo's or the port's CHU files) or an upstream CreateView change ([upstream PR workflow](/reference/gemrb-upstream-mrs.md)).
- `DSPauseMenu.SaveGame` / `NextSaveName` are the places to change. `pause_save_quit` checks `_state["last_save"]`.

## Done when
A scenario types a name in the pause menu's save view, saves, and the start menu's load view lists that name.
