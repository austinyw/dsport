---
type: architecture
title: "Music conversion (XMI -> OPL2 -> .mus)"
description: "How tools/music.py turns DS1's 23 GSEQ XMI tracks into AdLib-sounding WAV playlists: XMI parse checks, the OPL2 model as the Miles AIL driver drove it, and loop slicing."
status: draft
tags: [audio, music, opl2, xmi]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T09:00:00Z
---

# Music conversion (XMI -> OPL2 -> .mus)

> **Playback speed fixed (2026-12-01, [music-too-fast](/tasks/music-too-fast.md)):** the user heard the music in game "WAY too fast". Cause: GemRB's `MusicLoop::Load` (`core/Audio/MusicLoop.cpp`, shipped 0.9.5 and upstream master alike) sets `channels = 2` for every music stream ("GetChannels may report garbage") and only takes the sample rate from the file, so our **mono** WAVs played at twice their rate, an octave high. The old 22,050 Hz mono synth had the same fault, which fits the user calling it "terrible" too. Music WAVs are now written **stereo** (both channels the same). Sound effects (`D1S*.WAV`, mono) go through the sound path, which reads the channel count, and are unaffected. Whether the OPL2 sound itself is close enough to the Y: references waits for the user's ear check.

GemRB has no MIDI playback, so `tools/music.py` (`build_audio`, called by `build_game.py`) renders every DS1 `GSEQ` track to WAV and writes GemRB `.mus` playlists plus `songlist.2da`. Script use (`MUSIC`, `MUSIC_LEVEL`) is in [translator internals](/translation/translator-internals.md). Render one whole track for listening: `python tools/music.py <track> [out.wav]`.

## Sound choice
The user chose the **AdLib sound** (2026-12-01): an OPL2 (YM3812) model in pure numpy driven like DS1's Miles AIL AdLib driver with DS1's own `STDPATCH.AD`. No new build dependency (the install/build must stay Python + numpy, see [platform support](/project/platform-support.md)). Rejected: a General MIDI render with FluidSynth + soundfont (DS1 ships `GM1.BNK`/`GM2.BNK` too; it would sound orchestral, like the user's reference renders, but needs fluidsynth and a soundfont on every user's machine) and a compiled emulator (Nuked-OPL3; exact, but needs per-platform binaries).

**Rejected by ear (2026-12-02):** the user finds the OPL2 render awful at 22,050 Hz and in both 44,100 Hz variants. Their reference for DS1 is a YouTube playlist of the game in DOSBox on a Roland CM-64 (MT-32 family), i.e. the MT-32 score. Direction: with a DS2 path, play DS2's CD arrangement of the same tunes ([music-ds2-cd-tracks](/tasks/music-ds2-cd-tracks.md)); what DS1-only builds play is open in [music-sound-match](/tasks/music-sound-match.md).

**Three scores per track (2026-12-02):** DS1's `RESOURCE.GFF` has every track as GSEQ (General MIDI programs), LSEQ (Roland LA / MT-32 programs, no SysEx) and PSEQ (PC speaker); `CINE.GFF` has 4 of each. This tool reads only GSEQ. The user's CM-64 reference recordings (`work\music-ab\*.mp3` in the main checkout) are the LSEQ score. Routes and their dependencies: [music-sound-match](/tasks/music-sound-match.md).

## XMI parse: verified correct
- Reference: the user's `Y:\Music\Video Game Soundtracks\Dark Sun MIDI\MIDI\*.MID`, made by `XMI2MID.EXE` (Markus Hein). They are mostly DS2 (Wake of the Ravager) music; the GOG DS2 has only CD audio (`MUSIC\Track*.ogg`), no XMI (what plays each track: [DS2 CD audio tracks](/engine/ds2-cd-audio.md)). Three share themes with DS1 tracks: `08 - Ravager` ~ GSEQ 4, `02` ~ GSEQ 14, `12` ~ GSEQ 1. They are re-orchestrations, not the same sequences (checked 2026-12-01, `music-sound-match`): `08` has 9 channels and 2030 notes against GSEQ 4's 6 channels and 819 notes, with other programs (34/36/62/60/11/89/0 vs 0/0/32/0/11) and parts moved between channels (GSEQ 4's ch2 melody is `08`'s ch7). No reference's channel/program signature equals any GSEQ's, including `06` vs GSEQ 18 (the arena track). So a reference having "more instruments" says nothing about our synth.
- Our render drops nothing countable (2026-12-01): every program and drum key that the 23 GSEQs use is in STDPATCH.AD (bank 0 and 127), each GSEQ 18 channel renders at a normal level, and the 9-voice limit cuts 0-5 % of notes early (most in GSEQ 5, 9, 11). DS1 really asks for program 0 on three GSEQ 4 channels (explicit program changes, listed in TIMB).
- Brightness (first 60 s / one section, mono): reference `.ogg` centroid 406-430 Hz, 0.4-0.5 % of energy above 10 kHz; our 22,050 Hz render with the 10 kHz low-pass 280-350 Hz and 0.01 %; 44,100 Hz with no low-pass 540-740 Hz and 1.7-2.5 %; 44,100 Hz with a 14 kHz low-pass 350-450 Hz and 0.55-0.84 % (closest). The reference is also about 2x our RMS.
- Timing: XMI runs at a fixed **120 ticks/s**; the tempo meta events (FF 51) are informational, the tempo is already baked into the tick deltas (GSEQ 1: 53 ticks per beat at 444444 us, 50 at 416666). Ignoring them is right. The reference files use division 255 where 240 would match, so they run ~6 % fast. Re-checked over whole tracks (music-too-fast): aligning note sequences of the first 400 reference notes against every GSEQ (difflib), the six strong matches (`08`=GSEQ 4, `11`=3, `10`=16, `06`=18, `04`=19, `02`=14) all give our onset times / reference onset times = 1.059..1.063 (one 1.34 outlier from a mismatched section), each reference at its own single tempo; the `.ogg` renders last as long as their MIDIs. So the references are uniformly 255/240 fast and 120 ticks/s stands.
- Controllers DS1 uses: cc7 (176), cc1 mod wheel (92), cc91, XMIDI cc115/116/117/119/120. No pitch bend, sustain pedal, expression or cc114 bank select (bank 0 melodic, bank 127 drums by note). Peak polyphony 8..19 notes, above AIL's 9 OPL2 voices.

## The OPL2 model (render_segment / _render_note)
The old synth was a guess (made-up ADSR tables, arbitrary FM depth, linear volume); that is what sounded wrong. Now, per note:
- **AIL driving**: melodic patch `(0, program)` with signed transpose; drums `(127, note)` at the patch's fixed note. Composite volume `vel_graph[vel >> 3] * vol * expr` (vel_graph 82..127 in steps of 3); the carrier's output level (63 - TL) scales linearly with it, the modulator's too in additive mode. cc1 >= 64 turns chip vibrato on. **9 voices**: a keyed-off voice is reused (released longest ago), else the oldest note is stolen; a retaken voice fades over 1 ms.
- **Envelopes** in dB, at the datasheet rates (attack 2826 ms, decay/release 39281 ms 0-96 dB at rate 1, halving per rate step, effective rate 4R + key-scale offset), attack as the chip's geometric (att+1)/8 steps, linear-dB decay to SL (3 dB steps), EG type 0 keeps decaying at the release rate. KSL from the chip's ROM table, TL 0.75 dB steps, tremolo 1 dB / 3.7 Hz, vibrato 7 cents / 6.07 Hz (shallow, reg 0xBD bits clear).
- **FM**: a full-scale modulator shifts the carrier's phase by 4095/1024 cycles (Nuked-OPL3/MAME). **Feedback** `(out[n-1] + out[n-2]) >> (9 - fb)`: drum patches use a full-level modulator with fb 5..7, which the chip turns into noise (hi-hats, snares). While the loop gain is >= 1 that is run sample by sample (`_feedback_seq`, integer phase/output, cached by envelope); quieter feedback uses steady-state tables per (fb, waveform, level).
- Synthesis at 44.1 kHz, low-passed at 10 kHz and decimated to 22,050 Hz, written as 16-bit **stereo** WAV (must be stereo, see the note at the top; ~240 MB for all playlists). Fixed `GAIN` 0.22 keeps the tracks' relative loudness (loudest, GSEQ 12, peaks near 0.9; no clipping). All 23 tracks render in ~35 s.

## Slicing and loops
Each XMIDI branch section (cc120) becomes `DM<tt>_<s>.mus`: an intro WAV (A) from the section start to its longest FOR/NEXT loop, then the loop WAV (B) repeated. Each slice is rendered from only the notes starting in it; for a loop, release tails past its end are added onto its start, so a repeat sounds like the original. The intro's tails are cut at the A -> B change (a held note there stops). `THEME.mus` is GSEQ 17 section 1.
