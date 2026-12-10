---
type: task
title: 'Options menu: a Dark Sun options panel with rows'
description: 'Replace the placeholder Options view (the pause window''s four buttons) with a DS1-styled options panel that has room for more settings rows (sound, difficulty, walk/jog).'
status: draft
task_state: done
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

verify: [options_display, difficulty_options, pause_save_quit, pause_save_name]

## Context
- The first Options view reuses the Esc menu's placeholder window (GUIINV window 9: the CHU's three BTNHOR buttons moved up a row plus a made fourth): Back / MODE: FULL|WINDOW / SCALE: <height>, with a three-line label for hints. It has no room for further rows.
- DS1's own options panel (icons, sound and music sliders, GAME DIFFICULTY) is in captures 020 and 021 of [DS1 screen captures](/reference/ds1-captures.md).
- Settings waiting for a place: difficulty ([difficulty-settings](/tasks/difficulty-settings.md)), sound volumes, walk/jog ([walk-jog-button](/tasks/walk-jog-button.md)). Sound volumes and difficulty are GemRB game variables that `GemRB.SaveConfig()` stores in `gem-<ini>` natively; only Width/Height/Fullscreen need the cfg (`DSOptions` header).

## Do
- A panel (own CHU window or a made one) in DS1's style with one row per setting, the display rows first, room for the others.
- Keep `options_display` passing (or update it to the new controls).

## Done when
The Options panel looks like DS1's, holds the display rows and leaves rows for the planned settings; the scenario passes with all others.

Result (2026-12-10): done. Options in the Esc menu now hides the menu and opens `dsopts.chu` window 0 (`DSOptionsPanel.py`; CHU by `tools/optionsui.py`, background `dsoptwin.png` built in Stage A for DS1 and DS2 from the game's dialog-panel stone, nine-sliced, with a dark slot per row and a caption strip as in DS1 capture 021). Six rows: name label + stone value button (DSDLGBTN); row 0 Display mode FULL/WINDOW, row 1 Interface scale <height>; row 2 Difficulty (added when main brought difficulty-settings); rows 3-5 hidden, their empty slots waiting for sound, music, walk/jog. Back or Esc returns to the menu. `options_display` updated to the panel and PASSes (shot `scaled`: the panel with the caption 'Scale 768 at next start'). Follow-up: [options-sound-volume-rows](/tasks/options-sound-volume-rows.md) (proposed). Pitfall met: `AddAlias` with the CHU's own name fails ('ref cannot be null'), since LoadWindow already registers (name, 0).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED verify-missing options-menu-ds-panel options-menu-ds-panel: merge refused (nothing merged), the suite gate (finish-suite-gate): task options-menu-ds-panel has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

### Finish refusal 2 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:psionics_psp_pool

Handled (2026-12-10): after merging main (a607760b) the gate's DS1 suite passed 17/17; the DS2 failure was
the workers.stop kill. Gate rerun on the final commit (build/gate4.log).

### Finish refusal 3 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:ui_portrait_column, ds2:ds2_exit_d2rg01

Handled (2026-12-10): both failures are baseline (main: ui_portrait_column fails, ds2_exit_d2rg01 flaky); merged main again (4f54705e) and reran the gate.

### Finish refusal 4 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:ui_portrait_column

Handled (2026-12-10): main's ui-action-bar merge fixed ui_portrait_column; merged main again (5fd9b912). Main had
added a difficulty button to the old Options view (task difficulty-settings), which the panel replaces: it is
now panel row 2 (`DSOptionsPanel.NextDifficulty`, value EASY/BALANCED/HARD/HIDEOUS, caption 'Difficulty: <name>'),
and `difficulty_options` drives the panel (DSOPTS button 2). Gate rerun on the final commit.
