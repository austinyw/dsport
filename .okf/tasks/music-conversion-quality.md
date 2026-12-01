---
type: task
title: 'Music sounds wrong: fix the XMI conversion'
description: 'The converted area and menu music sounds terrible (user, 2026-12-01). Find whether the XMI parse, the home-made OPL2 synth or the slicing is at fault, and render music that sounds like the original.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/music.py, tools/build_game.py]
tags: [audio, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Music sounds wrong: fix the XMI conversion

## Goal
The music GemRB plays sounds like the original game's. User report (2026-12-01): "it sounds terrible, it was not converted correctly."

## Context
- Current converter: `tools/music.py` (from [music-and-sound](/tasks/music-and-sound.md)). It parses the 23 DS1 `GSEQ` XMI tracks, synthesizes them with a hand-written, approximate numpy 2-operator FM model (made-up ADSR tables `_ATTACK_S`/`_DECAY_S`, no real OPL2 emulation) using `STDPATCH.AD`, renders 22,050 Hz WAV, and cuts them into `.mus` playlists at XMIDI branch/loop points. Any of these steps can be wrong: the parse (timing at `XMI_HZ = 120`, note durations, controllers, pitch bend, the XMIDI FOR/NEXT loops), the synth, or the slice points.
- GemRB has no MIDI playback: music must end up as `.mus` playlists of WAV/OGG/ACM.
- **Reference recordings (user's own files)**: `Y:\Music\Video Game Soundtracks\Dark Sun MIDI\MIDI\*.MID` (20 MIDI files) and `Y:\Music\Video Game Soundtracks\Dark Sun MIDI\*.ogg` (renders of them). The files are named "NN - Ravager", so they are probably **Dark Sun 2 (Wake of the Ravager)** music, not DS1's. Check that first (compare note content against DS2's own XMI in `D:\Downloads\gemrb\games\Dark Sun 2`). Even if they are DS2's, they show what a correct XMI-to-MIDI conversion of this composer's tracks looks like, and running our parser on DS2's XMI and comparing it with these MIDI files tests the parse half on its own. Read them from Y:, do not copy them into the repo.
- The DS1 install also has General MIDI banks (`GM1.BNK`, `GM2.BNK`, `MIDITSR.EXE`) beside the AdLib `STDPATCH.AD`: the game supported GM output as well as OPL.

## Approach (suggestion)
1. Write each parsed XMI track out as a standard MIDI file (`.mid`) and listen to it in any MIDI player / compare with the reference MIDI. This splits "parse wrong" from "synth wrong".
2. Fix the parse if needed.
3. Replace the synth with something that sounds right. Options: (a) a real OPL2/OPL3 emulator (e.g. Nuked-OPL3 or ymfm via a Python binding, or a small C build) driven with AIL-style register writes from `STDPATCH.AD`, which is faithful to the AdLib original; (b) a General MIDI render with a soundfont (FluidSynth plus a freely licensed GM soundfont), which is closer to what the reference `.ogg` files sound like. Either adds a build dependency: say which in the result. If the choice is unclear, ask the user (AdLib sound vs General MIDI sound) and set `needs-user`.
4. Check the `.mus` slice points loop without clicks or gaps.

## Done when
`music_sound` and the full suite pass, and the user confirms by ear in a game launched from main that area music sounds right (set `needs-user` for that check).

## Depends on
- Nothing: this task can start now.
