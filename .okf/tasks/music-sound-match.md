---
type: task
title: 'Music: close the sound gap to the Y: references (instruments missing)'
description: 'After the 2x speed fix, the user A/Bs our OPL2 render with the Y: reference renders. If they still prefer the reference sound, improve the OPL2 model or, with the user''s OK, add a General MIDI render route.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/music-too-fast.md]
touches: [tools/music.py]
tags: [audio, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Music: close the sound gap to the Y: references

## Goal
The area music sounds close to `Y:\Music\Video Game Soundtracks\Dark Sun MIDI\*.ogg` (what the user heard on a Sound Blaster in 1993).

## Context
- [music-too-fast](/tasks/music-too-fast.md) fixed the speed (mono WAVs played 2x fast in GemRB). The user's answer in that task decides whether this task has work left: if they say the sound is fine, set this task `done` with that note.
- [Music conversion](/conversion/music-conversion.md): the OPL2 model, the rejected FluidSynth route. Matching reference tracks: `08`=GSEQ 4, `11`=3, `10`=16, `06`=18, `04`=19, `02`=14 (the references run 255/240 = 6 % fast).

- **User's answer (2026-12-01, arena music in game):** tempo "mostly correct" now; "the instruments don't seem like they're all fully there." The user doubts Claude can judge music by ear and may do this more by hand: do the countable checks first (step 1), then give the user A/B files to judge rather than deciding by proxy.
- The menu theme is still unheard: the game loads straight into the arena until [startup-menu](/tasks/startup-menu.md) exists.

## Approach
1. "Instruments missing" can be counted without ears: for a matched track (GSEQ 4 vs `08 - Ravager.MID`), compare per channel which programs and how many notes the reference MIDI has against what our render actually sounds (channels or patches we skip, notes dropped at the 9-voice OPL2 limit, percussion). Report the list to the user before changing the synth.
2. Compare spectra and envelopes of a matched section (our render vs the `.ogg`): the 10 kHz low-pass and 22,050 Hz rate are candidates for "dull"; rendering at 44,100 Hz is cheap to try.
3. A General MIDI route (FluidSynth + soundfont) is a new build dependency: only with the user's OK (`needs-user`).

## Done when
`music_sound` passes and the user confirms by ear that the music sounds close to the references.

## Depends on
- [music-too-fast](/tasks/music-too-fast.md) (needs-user: the user's ear check).
