---
type: task
title: 'Save game and quit to menu from the pause menu'
description: 'Add Save game and Quit to menu entries to DSPauseMenu so players can make the saves the start menu loads.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/start-menu-load-game.md]
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/pause_save_quit.json]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:30:00Z
sources:
  - id: start-menu-load-game
    resource: /tasks/start-menu-load-game.md
    title: 'Load saved game from the start menu'
---

# Save game and quit to menu from the pause menu

## Goal
The Esc pause menu ([esc-pause-menu](/tasks/esc-pause-menu.md)) offers "Save game" (a name, then `GemRB.SaveGame(None, name)` after `GUICommon.SetSaveDir()`, as GUISAVE.ConfirmedSaveGame does) and "Quit to menu" (`GemRB.QuitGame()` + `GemRB.SetNextScript("Start")`). Today a player has no way to make a save, so the start menu's LOAD SAVED GAME ([start-menu-load-game](/tasks/start-menu-load-game.md)) only lists saves made by scripts.

## Context
- `load_game` scenario: saves from a `py` step and returns with the harness `to_menu` step ([Scenario format](/testing/scenario-format.md)).
- Returning to Start.py with `SkipIntroVideos=1` starts a new game at once: see [start-menu-skipintro](/tasks/start-menu-skipintro.md).

## Done when
A scenario presses the pause menu's Save game and Quit to menu, then loads that save from the start menu.

## Depends on
- [start-menu-load-game](/tasks/start-menu-load-game.md)

## Result
The pause menu has two views on its three buttons: Resume / Save game / Quit, and Quit opens Back / Main menu / Exit game (control 0 is always the Esc button). Save game saves at once as `Save N` (the first unused N) and stays open with "Saved: Save N". GemRB GUIScripts cannot create a TextEdit, so a typed name is follow-up [pause-menu-save-name](/tasks/pause-menu-save-name.md). The harness gained an in-game `press` step. Pressing Main menu calls `DSHarness.QuittingToMenu`, so it acts like a `to_menu` step. Scenario `pause_save_quit` saves, quits and loads the save from the start menu. The text-centring offset that was already in the menu is follow-up [pause-menu-text-centering](/tasks/pause-menu-text-centering.md).
