---
type: task
title: 'Saving or loading warns: STON10L not found'
description: 'Every save/load logs a ResourceManager warning for the missing image STON10L.'
status: draft
task_state: open
priority: 7
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSUIMix.py, gemrb/GUIScripts/darksun/LoadScreen.py]
tags: [saves, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T19:05:00Z
---

# Saving or loading warns: STON10L not found

## Goal
No `[ResourceManager/WARN]: Couldn't find 'STON10L'` when a game is saved or loaded.

## Context
Found in task harness-start-from-save (2026-12-02): the run logs of `load_game`, `save_fixture` and `start_from_save` each show it once; scenarios without a save or load do not. Probably a GUIScript (GUISAVE/GUILOAD, a loading screen, or `GemRB.SaveGame`'s screenshot path) asks for a stone background the darksun build does not ship. Find who asks for it (grep the shipped GUIScripts and `D:\Downloads\gemrb\gemrb-wt\ship`), then ship the image or stop asking (never modify GemRB).

## Done when
`tools/harness.py load_game` and `start_from_save` report no STON10L warning.

## Depends on
- Nothing: this task can start now.
