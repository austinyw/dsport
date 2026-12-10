---
type: task
title: 'Options menu: a Dark Sun options panel with rows'
description: 'Replace the placeholder Options view (the pause window''s four buttons) with a DS1-styled options panel that has room for more settings rows (sound, difficulty, walk/jog).'
status: draft
task_state: in-progress
parent: options-menu-display
priority: 5
size: M
depends_on: [/tasks/options-menu-display.md]
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py, gemrb/GUIScripts/darksun/DSOptions.py, tests/scenarios/, tests/scenarios/options_display.json]
tags: [ui, options]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Options menu: a Dark Sun options panel with rows

Follow-up of [options-menu-display](/tasks/options-menu-display.md).

## Context
- The first Options view reuses the Esc menu's placeholder window (GUIINV window 9: the CHU's three BTNHOR buttons moved up a row plus a made fourth): Back / MODE: FULL|WINDOW / SCALE: <height>, with a three-line label for hints. It has no room for further rows.
- DS1's own options panel (icons, sound and music sliders, GAME DIFFICULTY) is in captures 020 and 021 of [DS1 screen captures](/reference/ds1-captures.md).
- Settings waiting for a place: difficulty ([difficulty-settings](/tasks/difficulty-settings.md)), sound volumes, walk/jog ([walk-jog-button](/tasks/walk-jog-button.md)). Sound volumes and difficulty are GemRB game variables that `GemRB.SaveConfig()` stores in `gem-<ini>` natively; only Width/Height/Fullscreen need the cfg (`DSOptions` header).

## Do
- A panel (own CHU window or a made one) in DS1's style with one row per setting, the display rows first, room for the others.
- Keep `options_display` passing (or update it to the new controls).

## Done when
The Options panel looks like DS1's, holds the display rows and leaves rows for the planned settings; the scenario passes with all others.
