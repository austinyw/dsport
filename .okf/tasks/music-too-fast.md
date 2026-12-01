---
type: task
title: 'Music plays WAY too fast and sounds worse after the OPL2 rewrite'
description: 'User ear check of music-conversion-quality failed (2026-12-01): "if anything, it''s worse. WAY too fast." The target is the user''s Y: drive reference renders, which match what they heard on a Sound Blaster in 1993.'
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [tools/music.py]
tags: [audio, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T10:30:00Z
---

# Music plays WAY too fast and sounds worse after the OPL2 rewrite

## Goal
Area and menu music play at the right speed and sound close to the user's reference renders.

**Result (2026-12-01):** speed fixed, waiting for the user's ear check. GemRB's `MusicLoop::Load` hard-codes 2 channels for every music stream, so our mono WAVs played at twice their rate (an octave high); `tools/music.py` now writes stereo WAVs. Tempo re-checked over whole tracks against six matching reference MIDIs: 120 ticks/s is right (the references run a uniform 255/240 = 6 % fast). Details in [music conversion](/conversion/music-conversion.md). Upstream fix filed as [upstream-music-channels](/tasks/upstream-music-channels.md); any remaining sound gap as [music-sound-match](/tasks/music-sound-match.md).

## Questions for the user (needs-user)
After main is rebuilt (`session.py finish` does it), start a DS1 game and listen to the menu theme and an area (the arena, D1RG2A):
1. Is the speed right now (no longer "WAY too fast", not an octave high)?
2. How close is the sound to the Y: `.ogg` renders? If you still prefer theirs, say what differs most (instruments, brightness, drums, loudness). That answer drives [music-sound-match](/tasks/music-sound-match.md), which may bring back the General MIDI (FluidSynth + soundfont) option.

Answer either here or in chat; then set this task `done`.

## User's ear check (2026-12-01, main's build, arena D1RG2A): done
- Speed: "now mostly at the correct tempo"; the user may file a task for small tempo adjustments later.
- Sound: "the instruments don't seem like they're all fully there." The user doubts Claude can judge music and may do that part more by hand. Carried to [music-sound-match](/tasks/music-sound-match.md).
- The menu theme could not be checked: the game loads straight into the arena (no start menu yet, [startup-menu](/tasks/startup-menu.md)).

## User feedback (2026-12-01, after listening to main's build of music-conversion-quality)
> oof, if anything, it's worse. WAY too fast. i played it in 1993 on a sound blaster, and it sounds pretty close to the Y: drive files I pointed to earlier.

Asked where they heard it (2026-12-01): "i did hear the music in game, it was just very hard to listen to." Nobody has played the WAV files outside GemRB yet, so step 1 (playback rate in GemRB) is the first suspect.

So the target is `Y:\Music\Video Game Soundtracks\Dark Sun MIDI\*.ogg` (and the `MIDI\*.MID` they were rendered from), not my idea of a "raw" OPL2 sound. Read them from Y:, never copy them into the repo.

## Context
- What was done: [music conversion](/conversion/music-conversion.md), task [music-conversion-quality](/tasks/music-conversion-quality.md). The concept's claims ("parse verified", "120 ticks/s is right") are now in doubt: re-check them, and correct the concept with what this task finds.
- My timing check only compared **one** track without tempo events (GSEQ 4 vs `08 - Ravager.MID`, onset intervals within 6 %), plus beat spacing inside GSEQ 1/14. It never compared whole-track durations, and never compared against the `.ogg` renders or what GemRB actually plays.
- The old synth also wrote 22,050 Hz mono WAV, and the user called that "terrible" too: a shared cause would fit both reports.

## Approach (check the cheap explanations first)
1. **Playback rate in GemRB.** Does GemRB play our mono 16-bit 22,050 Hz WAVs at the rate in their header? A 2x error would sound "way too fast" (and an octave high). Compare: a WAV from `build/ds1` played in a normal media player vs in game; GemRB's WAV/MUS import and mixer (read the source in `D:\Downloads\gemrb\gemrb`, do not modify the engine); what the other music in IE games uses (rate, channels). If that's the cause, render at whatever rate GemRB handles correctly (likely 44,100 Hz or stereo, or OGG/ACM).
2. **Whole-track tempo.** Compare our track lengths (`total_ticks / 120`) with the reference MIDIs' and `.ogg` durations for the matching tracks (`08` = GSEQ 4, `02` ~ GSEQ 14, `12` ~ GSEQ 1), and the note onsets over a whole track, not only the start. Check XMIDI timing in a second source (ScummVM `midiparser_xmidi.cpp`, Exult `xmidi.cpp`): fixed 120 Hz vs tempo events applied.
3. **Sound.** With speed fixed, compare our render with the matching `.ogg` by ear-proxies (spectrum, note lengths, envelope decay) and ask the user to listen to an A/B. If the user still prefers the reference sound, the General MIDI route (FluidSynth + soundfont) comes back as an option: ask before adding that dependency.

## Done when
`music_sound` and the full suite pass, and the user confirms by ear in a game launched from main that the music's speed is right and it sounds close to the Y: references (set `needs-user` for that check).

## Depends on
- Nothing: this task can start now.
