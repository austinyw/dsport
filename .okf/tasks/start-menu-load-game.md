---
type: task
title: 'Load saved game from the start menu'
description: 'Enable the start menu''s LOAD SAVED GAME button with a load screen for GemRB saves.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/startup-menu.md]
touches: [gemrb/GUIScripts/darksun/Start.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/load_game.json]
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

Result (2026-12-02): LOAD SAVED GAME is enabled when `GemRB.GetSaveGames()` has saves and turns the party picker into a load view (`Start.ShowSaves`: newest save first, name and save time, Next save / Load / Back); Load runs `GemRB.LoadGame(save)` + `GemRB.EnterGame()` as GUILOAD does. No new CHU window or DSLoad.py: the picker's controls are reused. `SaveGame.GetGameDate()` is not shown (IE strrefs missing from our dialog.tlk: blank text and a tlk seek error). The harness gained a `to_menu` step and `return_steps` ([Scenario format](/testing/scenario-format.md)); `load_game` saves, quits to the menu, loads through control 2/6 and checks the global restored. Follow-ups: [pause-menu-save-quit](/tasks/pause-menu-save-quit.md), [start-menu-skipintro](/tasks/start-menu-skipintro.md).

## Context
- [Start menu like the original](/tasks/startup-menu.md): `Start.LOAD_ID`; the button art is cycle 2 of `DSSTART.bam` (`tools/startui.py`).
- No darksun GUIScript saves or loads yet; the pause menu (`DSPauseMenu.py`) has no save entry ([esc-pause-menu](/tasks/esc-pause-menu.md)). Related: [save-load-area-init](/tasks/save-load-area-init.md).
- Native first: GemRB's `GemRB.GetSaveGames()` / `GemRB.LoadGame(save)` as the shipped `LoadScreen.py` uses them.

## Done when
A harness scenario saves, returns to the start menu, presses control 2 and loads the save (screenshot of the load screen).

## Depends on
- [startup-menu](/tasks/startup-menu.md)
