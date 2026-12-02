---
type: task
title: 'Music: close the sound gap to the Y: references (instruments missing)'
description: 'After the 2x speed fix, the user A/Bs our OPL2 render with the Y: reference renders. If they still prefer the reference sound, improve the OPL2 model or, with the user''s OK, add a General MIDI render route.'
status: draft
task_state: needs-user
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

## Findings (2026-12-01, steps 1 and 2): details in [Music conversion](/conversion/music-conversion.md)
- **The references are a different arrangement.** The `Y:` files are DS2 (Wake of the Ravager) re-orchestrations: `08` has 9 channels and 2030 notes against GSEQ 4's 6 channels and 819 notes, with other instruments. The arena plays GSEQ 18 (regions 1, 2, 4, 5: day section 1, battle section 6). Its "match" `06` has other instruments on every channel. No reference has the same channels and programs as any DS1 track. So the references have more instruments because DS1 never had them, not because our synth drops them.
- **Our render drops nothing countable.** Every patch the 23 tracks ask for exists in STDPATCH.AD, so nothing falls back or goes silent. Each GSEQ 18 channel renders at a normal level. The 9-voice limit ends 0-5 % of notes early, about what the real AIL driver does.
- **Brightness is the clear measurable gap.** Our 22,050 Hz output with its 10 kHz low-pass is duller than the references (spectral centroid 280-350 Hz vs 406-430 Hz; almost nothing above 10 kHz). A 44,100 Hz render with a 14 kHz low-pass comes closest (350-450 Hz). The reference is also about twice as loud (RMS).

## User's answer (2026-12-02)
- A, B and C: "they still sound awful." So brightness is not the fix; [music-render-44k](/tasks/music-render-44k.md) is closed unbuilt.
- A true DS1 reference is coming: the user is taking the tracks as MP3 from a YouTube playlist, "the music of Dark Sun: Shattered Lands, as played by the game running in DOSBox connected to a Roland CM-64 via a USB MIDI interface" (the CM-64 is an MT-32-family "Linear Arithmetic" synth: PCM samples plus synthesized waveforms). So what the user wants to hear is DS1's MT-32 score, not its AdLib one. MP3 is fine: `ffmpeg` is installed (`C:\Windows\SysWOW64\ffmpeg.exe`) and decodes to WAV for numpy.
- DS2 reuses DS1's music, "they just made it nicer": with both game paths the port should use DS2's music. Filed as [music-ds2-cd-tracks](/tasks/music-ds2-cd-tracks.md) (open, does not wait for this task).

## What is left here
What DS1-only builds should sound like. An OPL2 model cannot sound like an LA synth, so tuning `tools/music.py` further will not reach the CM-64 recordings. Not checked yet: whether DS1 ships MT-32 timbre data (SysEx in the XMI `TIMB` chunks or a patch file; DS2 ships `MT32MPU.ADV`), which an MT-32 route would need.

## Questions for the user
1. Where are the MP3s (folder), and do the file names say which tune or area each is? They become the reference for the track map and for any DS1-only route.
2. With DS1 alone (no DS2 path), which music?
   - a. Keep the OPL2 (AdLib) render as it is. No new dependency. (Proposed default, with DS2's CD audio as the nicer route.)
   - b. An MT-32 emulation (Munt): the closest to the CM-64 recordings, but it needs Roland's ROM files, which the user of the port must supply, and a new build dependency.
   - c. The installer takes an optional folder of the user's own recordings (such as these MP3s) and uses them as the area music. Exactly the sound you picked, nothing to synthesize; the files cannot ship with the port.
   - d. General MIDI with FluidSynth and a soundfont (rejected on 2026-12-01 as a new dependency; listed again because the OPL2 sound is now rejected by ear).
## Done when
`music_sound` passes and the user confirms by ear that the music sounds close to the references.

## Depends on
- [music-too-fast](/tasks/music-too-fast.md) (needs-user: the user's ear check).
