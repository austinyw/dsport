---
type: task
title: 'Music: render the General MIDI score with Windows'' GM set instead of the OPL2 model'
description: 'The user picked the sound of DS1''s GSEQ score on the Microsoft GS Wavetable Synth (general_midi_mid in Windows Media Player). Render GSEQ at build time with the PC''s own gm.dls; how (FluidSynth or our own DLS player) waits for the user''s answer in music-sound-match.'
status: draft
task_state: open
priority: 4
size: L
depends_on: [/tasks/music-sound-match.md]
touches: [tools/music.py, tools/build_game.py, tests/scenarios/music_sound.json]
tags: [audio, music]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T06:10:00Z
---

# Music: render the General MIDI score with Windows' GM set

## Goal
The port's DS1 music sounds like `work\music-ab\listen\general_midi_mid\*.mid` played in Windows Media Player, the sound the user called "the most perfect" (2026-12-02).

## Context
- [music-sound-match](/tasks/music-sound-match.md): the listening round, how the files were made, and the open questions this task waits for (which renderer; what non-Windows builds play).
- Windows Media Player plays a `.mid` through the Microsoft GS Wavetable Synth, whose instruments are `C:\Windows\System32\drivers\gm.dls` (3.4 MB, DLS level 1, Roland-licensed, part of Windows). It is the user's own file: read it at build time, never ship or commit it.
- GemRB has no MIDI playback ([Music conversion](/conversion/music-conversion.md)): the build must keep writing WAVs and `.mus` playlists, one intro and one loop slice per XMIDI section, as `tools/music.py` does today for the OPL2 model. Only the synth changes; `parse_xmi`, `_section_ranges` and `_write_mus` stay.
- The Microsoft synth itself renders only in real time to the sound card, so it cannot be the build's renderer.
- FluidSynth 2.6.3 loads `gm.dls` and rendered all 27 tracks (`listen\general_midi_windows_gm_dls\`); whether that sounds like Media Player is one of the user's open questions.
- [Platform support](/project/platform-support.md): install/build are plain Python (stdlib, Pillow, numpy). A native FluidSynth binary would be the first exception.

## Approach (after the answers)
1. Renderer, as the user chose: our own DLS level 1 player in numpy (wavetable with loop points, two envelopes, LFO, pan, no filter; `gm.dls` parsing), checked against the FluidSynth renders; or FluidSynth called at build time.
2. Render per section slice like the OPL2 route (notes starting in the slice, release tails wrapped into a loop's start), at 44,100 Hz stereo.
3. Fallback when `gm.dls` is missing (macOS, Linux, or a path the user gives): as the user chose (a free soundfont, or the OPL2 render).
4. Rebuild, run `music_sound`, then the user's ear check in game.

## Done when
A Windows build plays the GM-set music in game with correct section loops, the fallback works without `gm.dls`, `music_sound` passes, and the user confirms by ear.
