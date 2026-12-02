---
type: task
title: 'Music: render the General MIDI score with Windows'' GM set instead of the OPL2 model'
description: 'The user picked the sound of DS1''s GSEQ score on the Microsoft GS Wavetable Synth (general_midi_mid in Windows Media Player). Render GSEQ at build time with FluidSynth and the PC''s own gm.dls, reverb dialed back; a free soundfont where gm.dls is missing.'
status: draft
task_state: open
priority: 4
size: L
depends_on: []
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
- [music-sound-match](/tasks/music-sound-match.md): the listening round, how the files were made, and the user's answers.
- Windows Media Player plays a `.mid` through the Microsoft GS Wavetable Synth, whose instruments are `C:\Windows\System32\drivers\gm.dls` (3.4 MB, DLS level 1, Roland-licensed, part of Windows). It is the user's own file: read it at build time, never ship or commit it.
- GemRB has no MIDI playback ([Music conversion](/conversion/music-conversion.md)): the build must keep writing WAVs and `.mus` playlists, one intro and one loop slice per XMIDI section, as `tools/music.py` does today for the OPL2 model. Only the synth changes; `parse_xmi`, `_section_ranges` and `_write_mus` stay.
- The Microsoft synth itself renders only in real time to the sound card, so it cannot be the build's renderer.
- FluidSynth 2.6.3 loads `gm.dls` and rendered all 27 tracks (`listen\general_midi_windows_gm_dls\`); the user: it sounds like Media Player but with far too much echo (FluidSynth's default reverb and chorus).
- [Platform support](/project/platform-support.md): install/build are plain Python (stdlib, Pillow, numpy). A native FluidSynth binary is the first exception, taken because the user picked its sound.

## Approach
1. Renderer: FluidSynth at build time (user, 2026-12-02: its `gm.dls` render sounds right once the echo is dialed back). Reverb: the user picked **light reverb** (2026-12-02, "sounds like what I'm used to", [music-gm-reverb-choice](/tasks/music-gm-reverb-choice.md)): `-R 1 -C 0 -o synth.reverb.level=0.25 -o synth.reverb.room-size=0.2 -o synth.reverb.damp=0.5`, gain `-g 0.4`, as in `listen\general_midi_windows_gm_dls_light_reverb`. Keep the settings as constants.
2. Getting FluidSynth (proposal, not the user's words): `install.py` looks for `fluidsynth` on PATH or a `--fluidsynth` path; on Windows it may download the official release zip (v2.6.3 `win10-x64`, 9 MB: `fluidsynth.exe`, `libfluidsynth-3.dll`, `sndfile.dll`, `SDL3.dll`) into the work folder. Never commit the binaries. Without FluidSynth the build keeps the OPL2 render and says so.
3. Feed it MIDI, not WAV slices: write one standard MIDI file per section slice from `parse_xmi` (the scratch converter of 2026-12-02 used division 60 at 500000 us per quarter for 120 ticks/s and dropped controllers >= 110) and render each to 44,100 Hz stereo. Loop slices need their release tails wrapped onto the start as the OPL2 route does: render the slice with its tail and fold the tail in.
4. Fallback when `gm.dls` is missing (macOS, Linux): a free General MIDI soundfont (GeneralUser GS, 32 MB, downloaded at install, the `general_midi_fluidsynth_GeneralUserGS` sound). Default taken by Claude; the user can overrule.
5. Rebuild, run `music_sound`, then the user's ear check in game (`needs-user` if it is the only open point).
## Done when
A Windows build plays the GM-set music in game with correct section loops, the fallback works without `gm.dls`, `music_sound` passes, and the user confirms by ear.
