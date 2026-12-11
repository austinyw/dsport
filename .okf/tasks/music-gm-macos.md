---
type: task
title: 'Music: check the FluidSynth GM render on macOS'
description: 'The General MIDI music route has been checked on Windows and Linux (music-gm-posix) but not on macOS: check that Homebrew fluidsynth is found, GeneralUser GS is fetched, and the build renders DS1 music with it.'
status: draft
task_state: proposed
parent: music-gm-posix
priority: 5
size: S
touches: [tools/music.py, tools/fetch_fluidsynth.py]
tags: [audio, music, platform, needs-mac]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T02:30:00Z
---

# Music: check the FluidSynth GM render on macOS

## Goal
On macOS, `brew install fluidsynth` followed by `install.py` renders DS1's music through FluidSynth with GeneralUser GS.

## Justification
[music-gm-posix](/tasks/music-gm-posix.md) checked Linux only, because no Mac is available to the workers. The README still says macOS is untested. Homebrew ships a newer FluidSynth whose PATH location differs (`/opt/homebrew/bin`), which a non-login shell may not have on PATH.

## Done when
On a Mac, `fetch_fluidsynth.py` prints `music renderer: fluidsynth=.../fluidsynth soundfont=.../GeneralUser-GS.sf2` and a `music.build_audio` run prints `music: General MIDI via ...`. Its WAVs then match a Windows GeneralUser render the way the Linux ones did (same lengths, correlation near 1; see the Result in music-gm-posix). Without a Mac, this stays a user check.
