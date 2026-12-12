---
type: task
title: 'Options panel: Sound volume row also sets ambients and voices'
description: 'DS1 has one sound slider; the port''s Sound volume row sets only GemRB''s Volume SFX, so area ambients and voices stay at full volume when the player turns sound down.'
status: draft
task_state: done
parent: options-sound-volume-rows
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/DSOptions.py, tests/scenarios/options_display.json]
tags: [ui, options, sound]
verify: [options_display]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Options panel: Sound volume row also sets ambients and voices

Follow-up of [options-sound-volume-rows](/tasks/options-sound-volume-rows.md).

## Why
DS1's options panel has one music and one sound slider. GemRB splits sound into `Volume SFX`, `Volume Ambients` and `Volume Voices` (0.9.5 `core/Audio/AudioSettings.cpp`); the port's Sound volume row sets only `Volume SFX`, so at 0 the area ambients (and any voiced lines) still play at full volume. The player expects one "sound" control to silence all of them.

## Do
- `DSOptions.NextVolume("Volume SFX")` also sets and stores `Volume Ambients` and `Volume Voices` to the same value, and calls `GemRB.UpdateVolume(2)` (GEM_SND_VOL_AMBIENTS) so the playing ambients follow at once (as GUIOPT's ambient slider does).
- `options_display`: check all three variables and cfg keys after pressing the row.

## Done when
Turning the Sound row to 0 silences effects, ambients and voices at once and after a restart; the scenario passes with all others.

## Result
Result: the Sound row (`DSOptions.NextVolume('Volume SFX')`) now sets and stores `Volume SFX`, `Volume Ambients` and `Volume Voices` together (cfg keys, which win over the game ini at start, so they hold after a restart) and calls `GemRB.UpdateVolume(2)` for the playing ambients. `options_display` asserts all three variables and cfg keys after the press: PASS (run log `[DSOptions] Volume SFX/Volume Ambients/Volume Voices 75`).
