---
type: task
title: 'Music: render at 44,100 Hz with a gentler low-pass (if the user picks B or C)'
description: 'Brighten the OPL2 music: output at 44,100 Hz (the internal FS) with a 14 kHz low-pass, or none, instead of 22,050 Hz with a 10 kHz low-pass. Waits for the user''s A/B pick in music-sound-match.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/music-sound-match.md]
touches: [tools/music.py, tests/scenarios/music_sound.json]
tags: [audio, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Music: render at 44,100 Hz with a gentler low-pass

## Goal
The music's brightness gets close to the reference `.ogg` files, using the variant the user picks by ear in [music-sound-match](/tasks/music-sound-match.md) (B: 44,100 Hz with no low-pass, or C: 44,100 Hz with a 14 kHz low-pass).

**Result (2026-12-02): not built.** The user heard A, B and C: "they still sound awful." Brightness is not what is wrong; see [music-sound-match](/tasks/music-sound-match.md) and [music-ds2-cd-tracks](/tasks/music-ds2-cd-tracks.md).

## Context
- Wait for the user's answer in [music-sound-match](/tasks/music-sound-match.md). If they pick A (the current output), set this task `done` with that note.
- `tools/music.py`: `SAMPLE_RATE = 22050`, and `_decimate` low-passes at 10 kHz and halves `FS = 44100`. For C, keep `FS` as the output rate and low-pass at 14 kHz without decimating. For B, skip the filter (aliasing above 22 kHz is then the synth's own).
- The measurements are in [Music conversion](/conversion/music-conversion.md). The A/B files were made by monkeypatching `_decimate` (`work/music-ab`).
- WAV size doubles (binm music folder). `_pcm_to_wav` writes stereo on purpose (GemRB plays mono at 2x); keep it.

## Approach
1. Make the output rate and the cutoff constants, and render at the chosen variant.
2. Check `tests/scenarios/music_sound.json` for rate assumptions, then rebuild and run it.
3. Ask the user for an in-game ear check (needs-user if it is the only open point).

## Done when
`music_sound` passes at the new rate and the user confirms by ear in the game.
