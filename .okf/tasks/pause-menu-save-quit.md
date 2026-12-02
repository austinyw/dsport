---
type: task
title: 'Save game and quit to menu from the pause menu'
description: 'Add Save game and Quit to menu entries to DSPauseMenu so players can make the saves the start menu loads.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/start-menu-load-game.md]
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py]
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
