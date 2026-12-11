---
type: task
title: 'Music: render the General MIDI score with Windows'' GM set instead of the OPL2 model'
description: 'The user picked the sound of DS1''s GSEQ score on the Microsoft GS Wavetable Synth (general_midi_mid in Windows Media Player). Render GSEQ at build time with FluidSynth and the PC''s own gm.dls, reverb dialed back; a free soundfont where gm.dls is missing.'
status: draft
task_state: done
priority: 4
size: L
depends_on: []
touches: [tools/music.py, tools/build_game.py, tests/scenarios/music_sound.json]
tags: [audio, music]
verify: [music_sound]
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

## Status (2026-12-02, Claude): built and tested; waits for the user's ear check
- `tools/music.py`: `xmi_events` + `slice_smf` (XMI slice -> SMF) and `render_segment_gm` (FluidSynth, the light-reverb `FS_ARGS`, 44,100 Hz stereo, loop tails folded); `build_audio` uses it when `find_fluidsynth()` and `find_soundfont()` find something, else the OPL2 model (also with `DS_MUSIC=opl` / `install.py --opl-music`). `python tools/music.py [--opl] <track> [out.wav]` renders a whole track either way. Details: [Music conversion](/conversion/music-conversion.md).
- `tools/fetch_fluidsynth.py` (new): official FluidSynth 2.6.3 `win10-x64-cpp11` zip and GeneralUser GS, both SHA-256 pinned, into `paths.FLUIDSYNTH` (`D:\Downloads\gemrb\fluidsynth`, shared by all checkouts, outside git). `install.py` runs it in Stage A when nothing is found (GeneralUser only when there is no `gm.dls`) and takes `--fluidsynth` / `--opl-music`. Already installed on this PC from the 2026-12-02 downloads.
- Found while testing: some notes are held far past a slice's end (a GSEQ 2 loop rendered 65 s for a 13 s slice), which the loop fold would have stacked; the slice's note-offs are now capped 1.5 s past its end.
- Checked: full build (`music: General MIDI via ...\fluidsynth.exe with C:\Windows\System32\drivers\gm.dls`, all 109 playlists in about 12 s), `music_sound` PASS 3/3, fallback renders with GeneralUser GS (`DS_SOUNDFONT`) and OPL2 (`--opl`) both produce sound.
- Not done: no Linux/macOS run (FluidSynth from the package manager, not tested).

## For the user
- Ear check, outside the game: `D:\Downloads\gemrb\dsport\work\music-ab\listen\port_build_gm\` has `dm02_gm.wav` (arena track, whole, as the build renders it with gm.dls), `dm02_gu.wav` (the same with the GeneralUser GS fallback), and `THEMEA.wav` + `THEMEB.wav` (the main menu intro and loop slice exactly as shipped). Does it sound like the light-reverb files you picked?
- In game: start the game (main menu theme) and walk into the arena (D1RG2A); does the loop point sound seamless (no click, no gap, no doubled notes when it wraps)?
- Answer "sounds right" and this task is done; otherwise say what is off (too loud/quiet, echo, seam).

## User ear check (2026-12-03)
- The main menu loop wraps correctly (THEMEA/THEMEB): the loop slicing is right.
- **A has reverb, B does not**: `general_midi_windows_gm_dls_light_reverb\track02.mp3` (the pick) has the light reverb, the build's `port_build_gm\dm02_gm.wav` sounds dry, although `FS_ARGS` passes `-R 1` and the reverb options. Find why: compare the exact command line the light-reverb listening files were rendered with (task [music-gm-reverb-choice](/tasks/music-gm-reverb-choice.md)) against `render_segment_gm` (option names and order, the FluidSynth version, `-o` settings applied after the soundfont loads, the tail cut, gain), also whether `dm02_gm.wav` predates the reverb settings. Fix the build render so B matches A, re-render `port_build_gm\`, and ask the user to listen again (one `needs-user` step with the same Invoke-Item commands).

## Reverb check (2026-12-06, Claude): B has the same reverb as A, measured
No code change: the build render is not dry. Evidence (scratch scripts, all on track 2, 44,100 Hz):
- `port_build_gm\dm02_gm.wav` is byte-identical to a fresh `music.py 2` render with today's `FS_ARGS` (SHA-256 `4F865AE9…C535` both), so it does not predate the reverb settings.
- A (`light_reverb\track02.mp3`, decoded) and B have the same notes and timing: onset-envelope correlation 0.996 at scale 1.000, lag 0 (A just stops 2.5 s earlier, 80.1 s vs 82.7 s).
- Stereo side/mid energy, which FluidSynth's reverb raises: A 0.213, B 0.211, the same render with `-R 0` (dry) 0.164.
- Sample residual after gain match, as a share of A's RMS: A - B 0.104, A - dry 0.214. Round-tripping B through a 160 kbit/s MP3 (A's bitrate) alone leaves 0.071, so most of the A - B gap is MP3 coding.
So whatever the user heard as "A has reverb, B does not" is not in the reverb amount; maybe the MP3 vs WAV format or player, or simply that the light reverb is subtle. Next ear check uses WAVs only (below).

## Ear check 2 answer (user, 2026-12-07)
"A is still the best one. sounds better than B for sure, with _dry being closest." So the measurement above (same reverb amount) does not match what the user hears: B sounds worse than A, and `dm02_gm_dry.wav` sounds closest to A.
Next: find what differs between A and B other than the reverb send. Re-render A's way exactly (the command, FluidSynth version, gain, chorus, interpolation and sample rate used for the light-reverb listening set in [music-gm-reverb-choice](/tasks/music-gm-reverb-choice.md)) and diff it against `render_segment_gm`'s `FS_ARGS` option by option; check chorus (FluidSynth's default chorus is on), gain/limiting and the loop-tail folding. Make new WAVs that each change one thing, and ask the user again.

## What differed: dropped duration-0 notes (2026-12-10, Claude, fixed)
- A re-rendered exactly (`general_midi_mid\track02.mid`, today's `FS_ARGS`, same FluidSynth and gm.dls) matches the decoded MP3 (RMS 0.0424 both, same band energies), so A's render settings are the build's. Loudness, peaks (0.64, no clipping) and spectrum bands of A, B and dry are all within 2 %.
- A minus B (both straight from FluidSynth, no MP3) left residual only in seconds 3, 14-16, 19-20, 29-30 and 60-61. The MIDI diff: A has 10 notes B lacks, all XMIDI notes with **duration 0**: crash cymbals (49), snares (40), toms (48), a side stick (37) on channel 10 and one channel-8 note. `xmi_events` dropped them (`vel > 0 and dur > 0`); A's scratch converter kept them, and on a GM synth they ring. So B lacked accents A has; the user heard that as reverb/space.
- Fix (`tools/music.py`, `xmi_events`): duration-0 notes are kept and held until the next strike or off of the same key on that channel, at most `ZERO_DUR_HOLD` (2 s). After it, A minus B residual is 0.0007 of A's RMS (was 0.089), no second above 1e-3. Across DS1, 372 notes in 19 of the 23 GSEQ tracks came back (track 13: 69, 14: 46, 20: 38, 12: 35, 19: 30, 21: 28, ...).
- The OPL2 fallback (`parse_xmi`) still drops them: [music-opl-zero-dur-notes](/tasks/music-opl-zero-dur-notes.md).

## Ear check 3 (2026-12-10): for the user
```
$P = "D:\Downloads\gemrb\dsport\work\music-ab\listen\port_build_gm"
Invoke-Item "$P\track02_pick_as_wav.wav"     # A: your pick
Invoke-Item "$P\dm02_gm_v2.wav"              # B now: the build's render with the fix (SHA-256 5FDF7379...2C2D)
Invoke-Item "$P\dm02_gm.wav"                 # B before the fix, for reference (drum hits missing at 0:03, 0:15, 0:16, 0:19-0:20, 0:30, 1:01)
```
Answer "A and B v2 sound the same" (then the in-game check: main menu and arena D1RG2A, loop seams), or say what still differs.

## Ear check 2 (2026-12-06, answered above)
All four are WAV, same track, same player, so only the sound differs:
```
$P = "D:\Downloads\gemrb\dsport\work\music-ab\listen\port_build_gm"
Invoke-Item "$P\track02_pick_as_wav.wav"     # A: your light-reverb pick, decoded from its mp3
Invoke-Item "$P\dm02_gm.wav"                 # B: the build's render (light reverb)
Invoke-Item "$P\dm02_gm_dry.wav"             # the same with reverb off, for reference
Invoke-Item "$P\dm02_gm_more_reverb.wav"     # reverb level 0.5, room 0.4 (about twice the pick)
```
Answer one of: "A and B sound the same" (task done after the in-game check above), "I want more_reverb" (Claude switches `FS_ARGS` to level 0.5 / room 0.4 and rebuilds), or say what still differs.

## Other platforms (user question, 2026-12-03)
`gm.dls` is a Windows file, so Linux and macOS cannot get this exact sound. There the build uses FluidSynth from the package manager (`apt install fluidsynth`, `brew install fluidsynth`; `tools/fetch_fluidsynth.py` downloads only the Windows build) with the free GeneralUser GS soundfont, and without FluidSynth it falls back to the OPL2 model. So each platform has a route, but non-Windows players hear GeneralUser GS (`dm02_gu.wav` below), not gm.dls. The non-Windows route is untested: [music-gm-posix](/tasks/music-gm-posix.md).

## Commands for the user: A/B listening (PowerShell)
Each opens in your default player. A = the light-reverb render you picked (track02, the same track as the build's dm02), B = the build's gm.dls render (Windows), C = the GeneralUser GS fallback (Linux/macOS), D = the old OPL2 sound:
```
$L = "D:\Downloads\gemrb\dsport\work\music-ab\listen"
Invoke-Item "$L\general_midi_windows_gm_dls_light_reverb\track02.mp3"
Invoke-Item "$L\port_build_gm\dm02_gm.wav"
Invoke-Item "$L\port_build_gm\dm02_gu.wav"
cd D:\Downloads\gemrb\dsport; .venv\Scripts\python.exe tools\music.py --opl 2 "$env:TEMP\dm02_opl.wav"; Invoke-Item "$env:TEMP\dm02_opl.wav"
```
The main menu loop as shipped (intro, then the loop slice; listen to where the loop slice ends and wraps):
```
Invoke-Item "$L\port_build_gm\THEMEA.wav"
Invoke-Item "$L\port_build_gm\THEMEB.wav"
```
In game (main menu music plays at once; Alt+F4 to close):
```
cd D:\Downloads\gemrb
& "D:\Downloads\gemrb\gemrb-build\ship-install\gemrb.exe" -c "D:\Downloads\gemrb\dsport\build\darksun-ds1.cfg"
```

## Ear check 3 answer (user, 2026-12-10)
"Good enough for now." A and B v2 pass, and the main-menu loop seam was already confirmed on 2026-12-03. Task done.
