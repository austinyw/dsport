---
type: task
title: 'Load saved game from the start menu'
description: 'Enable the start menu''s LOAD SAVED GAME button with a load screen for GemRB saves.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/startup-menu.md]
touches: [gemrb/GUIScripts/darksun/Start.py, gemrb/GUIScripts/darksun/DSLoad.py, tools/startui.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:59:00Z
sources:
  - id: startup-menu
    resource: /tasks/startup-menu.md
    title: 'Start menu like the original'
---

# Load saved game from the start menu

## Goal
The DS1 menu's LOAD SAVED GAME button (start.chu control 2, disabled since [startup-menu](/tasks/startup-menu.md)) opens a load screen listing GemRB saves and loads the chosen one.

## Context
- [Start menu like the original](/tasks/startup-menu.md): `Start.LOAD_ID`; the button art is cycle 2 of `DSSTART.bam` (`tools/startui.py`).
- No darksun GUIScript saves or loads yet; the pause menu (`DSPauseMenu.py`) has no save entry ([esc-pause-menu](/tasks/esc-pause-menu.md)). Related: [save-load-area-init](/tasks/save-load-area-init.md).
- Native first: GemRB's `GemRB.GetSaveGames()` / `GemRB.LoadGame(save)` as the shipped `LoadScreen.py` uses them.

## Done when
A harness scenario saves, returns to the start menu, presses control 2 and loads the save (screenshot of the load screen).

## Depends on
- [startup-menu](/tasks/startup-menu.md)
