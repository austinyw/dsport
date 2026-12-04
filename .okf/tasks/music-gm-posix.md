---
type: task
title: 'Music: check the FluidSynth GM render on Linux and macOS'
description: 'The General MIDI music route (music-gm-render) was only run on Windows. On Linux/macOS there is no gm.dls: check fluidsynth from the package manager is found on PATH, GeneralUser GS is fetched, and the build renders music with it.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/music-gm-render.md]
touches: [tools/music.py, tools/fetch_fluidsynth.py, tools/install.py]
tags: [audio, music, platform]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T21:20:00Z
---

# Music: check the FluidSynth GM render on Linux and macOS

## Goal
`install.py` on Linux/macOS renders DS1's music through FluidSynth with GeneralUser GS, like the Windows build does with gm.dls.

## Context
- [music-gm-render](/tasks/music-gm-render.md), [Music conversion](/conversion/music-conversion.md), [Platform support](/project/platform-support.md).
- `find_fluidsynth()` looks at `$DS_FLUIDSYNTH`, `paths.FLUIDSYNTH/bin`, then PATH; `fetch_fluidsynth.py` downloads only the Windows zip and tells other systems to use the package manager. Untested: FluidSynth `-F x.wav -T wav -O s16` flags on distro builds (older 2.x), and the GeneralUser raw URL staying put (its hash is pinned).

## User question (2026-12-03): FluidSynth as a prerequisite?
Yes, as a recommended (not required) one: README.md "Requirements" now lists it with the apt/brew commands and says the build falls back to OPL2 music without it. This task should also make `install.py` print that package command when it finds no FluidSynth on Linux/macOS, and correct the README if the commands turn out wrong.

## Done when
A Linux (WSL is fine) build prints `music: General MIDI via .../fluidsynth with .../GeneralUser-GS.sf2` and `music_sound` (or a WAV check) passes; any fix is in the same commit.
