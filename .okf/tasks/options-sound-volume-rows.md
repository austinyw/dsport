---
type: task
title: 'Options panel: sound and music volume rows'
description: 'Fill two of the options panel''s empty rows with the sound-effects and music volumes (GemRB variables stored in the cfg), DS1''s two slider rows.'
status: draft
task_state: done
parent: options-menu-ds-panel
priority: 5
size: S
depends_on: [/tasks/options-menu-ds-panel.md]
verify: [options_display, difficulty_options, ui_hotkeys]
touches: [gemrb/GUIScripts/darksun/DSOptionsPanel.py, gemrb/GUIScripts/darksun/DSOptions.py, tests/scenarios/options_display.json]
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

## Result (2026-12-11)
- Rows 3 and 4 of `DSOptionsPanel` are "Sound volume" and "Music volume"; each press steps `Volume SFX` / `Volume Music` to the next of 0/25/50/75/100 (wrapping; a value between steps goes up to the next) via `DSOptions.NextVolume`, shows it on the button and in the caption. Row 2 was already Difficulty, so the volumes took rows 3/4 (row 5 is Keys).
- Applied at once: 0.9.5 `AudioSettings` reads `Volume SFX` for every sound it plays (`core/Audio/AudioSettings.cpp:206`); the playing music follows `GemRB.UpdateVolume(1)`, as GUIOPT's music slider does.
- Stored as cfg keys (`WriteCfg`), not by `GemRB.SaveConfig` (which would write gem-darksun.ini into the shared game folder, see DSOptions' difficulty note). Kept after a restart: 0.9.5 copies every cfg key into the variables (`core/InterfaceConfig.cpp:327`) and `InitializeVarsWithINI` skips variables already set (`core/Interface.cpp:2349`).
- `options_display` presses both rows: run log shows `Volume SFX 50 -> 75` and `Volume Music 50 -> 75`, both written to the run's harness.cfg; the scenario PASSes (DS1).
- Follow-up proposed: [options-sound-row-ambients](/tasks/options-sound-row-ambients.md) (the Sound row leaves ambients and voices at full volume).
- Gate (`session.py gate --build`, after merging main for `init-queue-lost-on-arrival`'s `count_creatures_cap` fix): DS1 17/17, DS2 12/12 (`ds2_west_gate` flaky, passed on rerun), finish precheck passed.
