---
type: task
title: 'Walk/jog button and feedback'
description: 'Show the walk/jog state on screen (a button or a message) besides the R key.'
status: draft
task_state: in-progress
priority: 7
size: S
depends_on: [/tasks/walk-jog-toggle.md]
touches: [gemrb/GUIScripts/darksun/DSHotkeys.py, gemrb/GUIScripts/darksun/DSActionBar.py]
tags: [ui, movement]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:30:00Z
---

# Walk/jog button and feedback

## Goal
The player can see and change walk/jog without knowing the R key: a toggle button in the game UI (or the pause/options menu), and a short message when the mode changes.

## Context
- [Movement run mode](/gameplay/movement-run-mode.md): R calls `Game.ToggleAlwaysRun` via `override/keymap.ini`; the state is the `Always Run` var.
- The KeyMap works only while GameControl has the keyboard, so a button is the only way while a window is open.

## Done when
A scenario presses the button (`press` step) and sees `Always Run` flip.

## Depends on
- [walk-jog-toggle](/tasks/walk-jog-toggle.md)
