---
type: task
title: 'Options panel: sound and music volume rows'
description: 'Fill two of the options panel''s empty rows with the sound-effects and music volumes (GemRB variables stored by SaveConfig), DS1''s two slider rows.'
status: draft
task_state: in-progress
parent: options-menu-ds-panel
priority: 5
size: S
depends_on: [/tasks/options-menu-ds-panel.md]
touches: [gemrb/GUIScripts/darksun/DSOptionsPanel.py, tests/scenarios/options_display.json]
tags: [ui, options, sound]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Options panel: sound and music volume rows

Follow-up of [options-menu-ds-panel](/tasks/options-menu-ds-panel.md).

## Why
DS1's options panel (capture 021, [DS1 screen captures](/reference/ds1-captures.md)) has a music and a sound slider. The port's panel (`DSOptionsPanel.py`, `dsopts.chu`) has six rows; only the two display rows are used, rows 2-5 wait for settings. No task covers the volume rows yet (difficulty and walk/jog have [difficulty-settings](/tasks/difficulty-settings.md) and [walk-jog-button](/tasks/walk-jog-button.md)).

## Do
- Rows 2 and 3 of `DSOptionsPanel`: "Sound volume" and "Music volume", each a value button that steps through 0/25/50/75/100 (or a slider control placed in the row's slot), setting GemRB's `Volume SFX` / `Volume Music` variables and applying them the way GemRB's own options do (look up the GUIOPT handlers first), then `GemRB.SaveConfig()`.
- Extend `options_display` to press each row and check the variable.

## Done when
Both rows change the volume at once and keep it after a restart; the scenario passes with all others.
