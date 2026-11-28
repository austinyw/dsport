---
type: task
title: '1280x720 as the default resolution'
description: 'build_game.write_cfgs writes Width=1280 Height=720 (user choice after widescreen); the suite runs at 720p and the widescreen scenario covers 1920x1080.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/widescreen.md]
touches: [tools/build_game.py, tests/scenarios/widescreen.json]
tags: [display, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T01:00:00Z
---

# 1280x720 as the default resolution

## Goal
The game's cfg (and the harness, which starts from it) runs at 1280x720 instead of 1024x768 (user decision, 2026-11-28, after [widescreen](/tasks/widescreen.md)).

Result: the cfg is 1280x720; all 48 scenarios pass at it with no changes (clicks are in area coordinates), and `widescreen` now runs at 1920x1080.

## Context
- [widescreen](/tasks/widescreen.md): the GUI works at 16:9; the dialog panel per width is in [dialog-continue-window](/engine/dialog-continue-window.md).

## Approach
1. `write_cfgs()`: Width=1280, Height=720.
2. Scenario `widescreen` moves to 1920x1080 so the suite covers both 16:9 sizes.

## Done when
All scenarios pass at the new default.

## Depends on
- [widescreen](/tasks/widescreen.md)
