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

## User's answer (2026-12-02, second round)
- The CM-64 MP3s are in `D:\Downloads\gemrb\dsport\work\music-ab\` (main checkout, not committed): 27 files, `NN. ... - R<nn> - <place>.mp3` for R01-R23 (Slave Pens, Arena, Sewers, ... Menu = R17) and C1-C4 (Opening, Arena Introduction, Ending, Credits). Whether R<nn> is the GSEQ/LSEQ id or the region number is not checked (the arena is R02, and the arena plays track 18).
- DS1-only music: "b [MT-32 emulation], if it's legal to provide that. What new dependencies would d introduce?" Answered in chat (below); the choice between b and d is still the user's.

## Findings (2026-12-02): DS1 ships its MT-32 score
- `RESOURCE.GFF` holds each of the 23 tracks three times: **GSEQ** (General MIDI: GSEQ 4 asks for programs 0, 11, 32), **LSEQ** (Roland LA / MT-32: LSEQ 4 asks for programs 35 and 3, 811 note-ons against 819) and **PSEQ** (tiny, 738 bytes for track 4: PC speaker). `CINE.GFF` has 4 of each (the C1-C4 cinematics). DS2's `RESOURCE.GFF` has none.
- No LSEQ has a SysEx event (no 0xF0 byte in any EVNT chunk), so the MT-32 score uses the synth's built-in timbres unless the driver loads custom ones another way (not checked).
- The port renders **GSEQ** through an OPL2 model. The CM-64 recordings are **LSEQ** on an LA synth. An MT-32 emulation would play LSEQ; a General MIDI render would play GSEQ, as DS1 did on GM cards.
- GOG's `SOUND.CFG` for DS1 names `mt32mpu.adv` (DOSBox plays it on its MIDI device).

## The two routes for DS1-only builds (told to the user)
- **b. MT-32 emulation**: `libmt32emu` (Munt, LGPL) is free to ship or call. Roland's ROM images (MT-32 or CM-32L control and PCM ROM) are Roland's copyright and cannot ship with the port; Munt, ScummVM and DOSBox all make the user supply them. So b means an optional `--mt32-roms <dir>`; without ROMs another route is needed. New dependencies: a native Munt binary per platform (the `mt32emu-smf2wav` tool or the library), only at build time.
- **d. General MIDI**: FluidSynth (LGPL, a native binary per platform, with its own DLLs on Windows) plus a GM soundfont file (GeneralUser GS about 30 MB, FluidR3_GM about 140 MB, TimGM6mb about 6 MB; all free to redistribute, licences differ), only at build time. Without FluidSynth: our own small SF2 sample player in numpy, then the soundfont file is the only new dependency, at lower fidelity (no reverb or chorus) and more work.

## Questions for the user
1. Do you own, or can you dump, the MT-32 / CM-32L ROMs? If yes: build b as an optional `--mt32-roms` route?
2. What do builds without ROMs and without DS2 play: the current OPL2 render (a), or General MIDI (d: FluidSynth, or our own SF2 player)?
## Done when
`music_sound` passes and the user confirms by ear that the music sounds close to the references.

## Depends on
- [music-too-fast](/tasks/music-too-fast.md) (needs-user: the user's ear check).
