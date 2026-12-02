---
type: task
title: 'Walk/jog toggle'
description: 'Jog is the default; add a UI toggle (GemRB.GameControlToggleAlwaysRun).'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/, gemrb/override/keymap.ini, gemrb/override/keymap.2da, tools/harness.py, tests/scenarios/walk_jog_toggle.json]
tags: [ui, movement]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Walk/jog toggle

## Goal
A button or hotkey switches walk/jog ([Movement run mode](/gameplay/movement-run-mode.md)).

Result (2026-12-01): the R key toggles walk/jog through GemRB's own KeyMap (`gemrb/override/keymap.ini` + `keymap.2da` -> `Game.ToggleAlwaysRun` -> `GemRB.GameControlToggleAlwaysRun`); scenario `walk_jog_toggle` (harness KEYS gained `r`). It also showed jog-by-default never reached the engine (GameControl is created before EnterGame), fixed in `Game.EnterGame`. An on-screen button is filed as [walk-jog-button](/tasks/walk-jog-button.md).

## Done when
Toggle works in a scenario.

## Depends on
- Nothing: this task can start now.
