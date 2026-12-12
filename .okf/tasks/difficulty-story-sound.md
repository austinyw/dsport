---
type: task
title: 'Difficulty: which sound the Story level plays'
description: 'The originals have no Story level; the port plays Easy''s difficulty sound for it until the user picks another.'
status: draft
task_state: proposed
parent: difficulty-voice-cues
priority: 7
size: S
depends_on: [/tasks/difficulty-voice-cues.md]
touches: [gemrb/GUIScripts/darksun/DSOptions.py]
tags: [ui, audio, needs-user-answer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Difficulty: which sound the Story level plays

## Why
[difficulty-voice-cues](/tasks/difficulty-voice-cues.md) plays each original level's sound on a change (DS1 BVOC 79/76/75/9, DS2 205/143/231/24 for Easy..Hideous, from DSUN.EXE). Story ([difficulty-story-mode](/tasks/difficulty-story-mode.md)) is the port's own fifth level, and the user asked for a proposal and to be asked.

## Proposal (implemented as the default)
Story plays Easy's sound (DS2 `D2S205` "Make way for the Queen's Garbage", DS1 `D1S079`): Story is "easier than Easy", so the same cue fits. Alternatives: no sound, or another BVOC (e.g. a gentle one picked by ear from `extract/ds1/sound`, `extract/ds2/sound`).

## Do
Ask the user: keep Easy's sound for Story, play nothing, or name another clip. Change `DSOptions.DifficultySound` (the `max(slider - 1, 0)` index) and the Story entry expected in `difficulty_sounds` / `ds2_difficulty_sounds` if they pick something else.
