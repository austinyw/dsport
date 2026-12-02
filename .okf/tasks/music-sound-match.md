---
type: task
title: 'Music: close the sound gap to the Y: references (instruments missing)'
description: 'After the 2x speed fix, the user A/Bs our OPL2 render with the Y: reference renders. If they still prefer the reference sound, improve the OPL2 model or, with the user''s OK, add a General MIDI render route.'
status: draft
task_state: done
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

**Result (2026-12-02):** the OPL2 model cannot be tuned to what the user wants. The user picked DS1's General MIDI score (GSEQ) on Windows' own GM set (`gm.dls`), rendered at build time with FluidSynth, reverb dialed back. Build: [music-gm-render](/tasks/music-gm-render.md).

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

## Third round (2026-12-02): listening files, GOG's DOSBox, the playlist notes
The user wants to hear every route before choosing. Files in `D:\Downloads\gemrb\dsport\work\music-ab\listen\` (main checkout, not committed; `trackNN` = RESOURCE.GFF id, `cine26-29` = CINE.GFF; every file plays all sections of a track once, in order):
- `general_midi_windows_gm_dls\*.mp3`: GSEQ through Windows' own General MIDI set (`C:\Windows\System32\drivers\gm.dls`), rendered with FluidSynth. Meant to be what GOG's DOSBox plays (next point).
- `general_midi_fluidsynth_GeneralUserGS\*.mp3`: GSEQ through FluidSynth 2.6.3 with the free GeneralUser GS soundfont (32 MB). This is route d.
- `general_midi_mid\*.mid`, `roland_mt32_mid\*.mid`, `pc_speaker_mid\*.mid`: the three scores as standard MIDI files (120 ticks/s, XMIDI-only controllers dropped). The LSEQ files need an MT-32 synth; on a General MIDI synth they play with wrong instruments.
- `pc_speaker_wav\*.wav`: PSEQ as a plain square wave (22 tracks; PSEQ 17 and the cinematics are empty).
- Roland LA: the user's CM-64 MP3s in `work\music-ab\` are that version.
- Made with a scratch script (XMI -> SMF, square-wave render) and downloaded FluidSynth; nothing of it is in the repo. Not checked by ear (Claude cannot listen); only that every file rendered with sound.

**How GOG's DOSBox gets its sound** (`games\Dark Sun\dosbox_darksun.conf`, `SOUND.CFG`): `mpu401=intelligent`, `mididevice=default`, `midiconfig=` empty, and the game's music driver set to `mt32mpu.adv` (the MPU-401 driver, used for both Roland and General MIDI). DOSBox passes the MIDI to the Windows default MIDI device, the Microsoft GS Wavetable Synth, which is part of Windows (`gm.dls`, Roland-licensed). GOG ships no ROM and no soundfont. Not checked: which score the `SOUND.CFG` setting selects (GSEQ is assumed, since a GM synth is behind it).

**The playlist's notes** (user paste, by the uploader who recorded it): GSEQ is for General MIDI **and FM** devices, LSEQ for Roland LA, PSEQ for the PC speaker; `Rnn` = RESOURCE.GFF track, `Cn` = CINE.GFF; a track has about 5 (up to 8) subsequences (exploration, combat, plot events) and the sound system loops one until the game switches. The LA score uses MT-32 percussion effects (whistle) and sounds only later units have (wind, thunder on CM units and LAPC cards): so an emulation needs the **CM-32L** ROMs, not the MT-32's. An FM playlist exists too: https://www.youtube.com/playlist?list=PLNXHw_ipV81hhOjy3NK5cLVxYhg19g6kz (LA: https://www.youtube.com/playlist?list=PLNXHw_ipV81jl35mmyF7-zvx1m2OWMaG5). Music: Cooksey.

**ROMs for route b** (the user has no hardware or CDs): Munt wants `CM32L_CONTROL.ROM` (64 KB) and `CM32L_PCM.ROM` (1 MB), or `MT32_CONTROL.ROM` (64 KB) and `MT32_PCM.ROM` (512 KB) without the CM-only effects. They were never on the game CDs: they are dumps of the chips in a Roland unit, and Roland does not license them for download.

**A new route, e: Windows' own GM set at build time.** On Windows the build could render GSEQ with `gm.dls` (already on the user's PC, nothing shipped); other platforms would need route d or a.

## Fourth round (2026-12-02): the user's pick
- "The stuff in general_midi_mid\ is what sounds the most perfect when I play it in Windows Media Player." That is the GSEQ score on the Microsoft GS Wavetable Synth (`gm.dls`): route e. Build task: [music-gm-render](/tasks/music-gm-render.md), which waits for the questions below.
- "The more I think about it, the more I think you should drop my instructions about DS2 music being used in DS1." [music-ds2-cd-tracks](/tasks/music-ds2-cd-tracks.md) is closed unbuilt.
- What else is needed (told to the user): GemRB cannot play MIDI, so the build must render the files to audio; Media Player's synth only plays live to the sound card, so the build needs another renderer that reads `gm.dls`; `gm.dls` exists only on Windows and cannot ship.

## Fifth round (2026-12-02): the route is chosen
- The FluidSynth + `gm.dls` MP3s "DO sound like it though they have a LOT of echo. That would have to be dialed back. They sound like they're recorded feet away from each instrument instead of close by." Cause: FluidSynth's reverb and chorus are on by default. Re-rendered in `listen\general_midi_windows_gm_dls_dry\` (reverb and chorus off) and `..._light_reverb\` (reverb level 0.25, room 0.2, damp 0.5, chorus off).
- "Are 2 or 3 necessary if 1 can be tweaked to sound a little better?" No: liking the FluidSynth render settles the renderer (FluidSynth at build time), and with FluidSynth the non-Windows fallback is a free soundfont by default. Both are defaults taken by Claude, not the user's words; the user can overrule them.
- Which of dry / light reverb, and the in-game ear check, belong to [music-gm-render](/tasks/music-gm-render.md), which no longer waits for this task.
## Done when
`music_sound` passes and the user confirms by ear that the music sounds close to the references.

## Depends on
- [music-too-fast](/tasks/music-too-fast.md) (needs-user: the user's ear check).
