---
type: task
title: 'Difficulty: play the original game''s sound on each level change'
description: 'Once difficulty-voice-cues has traced which sounds DS1 and DS2 play per difficulty level, convert them in each game''s build and play the level''s sound from DSPauseMenu.NextDifficulty, with an audio scenario.'
status: draft
task_state: done
parent: difficulty-voice-cues
priority: 6
size: S
depends_on: [/tasks/difficulty-voice-cues.md]
touches: [gemrb/GUIScripts/darksun/DSOptions.py]
verify: [difficulty_sounds, ds2_difficulty_sounds]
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

## Result (2026-12-12)
- Already shipped by the parent [difficulty-voice-cues](/tasks/difficulty-voice-cues.md) (commits 9978dc17, 2e7e0c33): the build already writes every BVOC as `D1S<nnn>` / `D2S<nnn>`, so no new resrefs or build change were needed; `DSOptions.NextDifficulty` plays `DifficultySound(index)` (DS2 205/143/231/24, DS1 79/76/75/9, Story = Easy's sound for now) with `GemRB.PlaySound`.
- Proof: the parent's `"audio": true` scenarios `difficulty_sounds` (DS1) and `ds2_difficulty_sounds` (DS2), rerun by this task's gate. Story's own sound waits on [difficulty-story-sound](/tasks/difficulty-story-sound.md).
