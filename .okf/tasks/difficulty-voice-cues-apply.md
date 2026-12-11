---
type: task
title: 'Difficulty: play the original game''s sound on each level change'
description: 'Once difficulty-voice-cues has traced which sounds DS1 and DS2 play per difficulty level, convert them in each game''s build and play the level''s sound from DSPauseMenu.NextDifficulty, with an audio scenario.'
status: draft
task_state: open
parent: difficulty-voice-cues
priority: 6
size: S
depends_on: [/tasks/difficulty-voice-cues.md]
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py, tools/build_game.py, tools/build_ds2.py]
tags: [ui, audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T08:00:00Z
---

# Difficulty: play the chosen voice clip on each level change

## Goal
Picking Easy, Balanced, Hard or Hideous in the Options view plays the clip the user chose for that level in [difficulty-voice-cues](/tasks/difficulty-voice-cues.md) (candidates and open questions there).

## Do
- Read the user's answers in the parent task: the four `SPCHn` ids, and what DS1 does (DS2 clips need the DS2 install; a DS1-only player may not have it).
- Install the four clips under fixed resrefs (e.g. `DSDIFF1`-`DSDIFF4`) through the existing VOC-to-WAV pipeline ([music-and-sound](/tasks/music-and-sound.md)); skip with a warning when the source game is missing.
- In `DSPauseMenu.NextDifficulty` call `GemRB.PlaySound` with the level's resref after the level is applied.

## Done when
Each level plays its chosen clip on change; a scenario with `"audio": true` checks the clip is played (DS2, and DS1 if the user chose clips for it).

Updated (user, 2026-12-11): the sounds are the ones the original games play on a difficulty change (DS2: Queen's Garbage line, shriek, "Die!", angry yell; DS1: spell-effect sounds), traced in [difficulty-voice-cues](/tasks/difficulty-voice-cues.md), not picked from a shortlist. Story ([difficulty-story-mode](/tasks/difficulty-story-mode.md)) needs one too.
