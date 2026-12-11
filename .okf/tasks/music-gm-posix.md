---
type: task
title: 'Music: check the FluidSynth GM render on Linux and macOS'
description: 'The General MIDI music route (music-gm-render) was only run on Windows. On Linux/macOS there is no gm.dls: check fluidsynth from the package manager is found on PATH, GeneralUser GS is fetched, and the build renders music with it.'
status: draft
task_state: done
verify: [music_sound]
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

## Result (2026-12-11)
Done on Linux; macOS is split off to [music-gm-macos](/tasks/music-gm-macos.md) (proposed; needs a Mac).
- **Setup**: WSL Ubuntu 26.04, no sudo, so Ubuntu's own `fluidsynth` 2.4.8 package and its missing libraries were fetched with `apt-get download`, unpacked with `dpkg -x` under `/tmp`, and put on PATH through a small `LD_LIBRARY_PATH` wrapper. The binary and flags are the distro's own; only the install route differs.
- **Lookup**: with a fresh `DS_FLUIDSYNTH_DIR`, `fetch_fluidsynth.py` fetched GeneralUser GS from the pinned raw URL (hash matched) and printed `music renderer: fluidsynth=/tmp/fsdeb/bin/fluidsynth soundfont=/tmp/fsroot/GeneralUser-GS.sf2`.
- **Build**: `music.build_audio(DS1)` printed `music: General MIDI via /tmp/fsdeb/bin/fluidsynth with /tmp/fsroot/GeneralUser-GS.sf2`, built 111 sounds, 108 songs and 45 regions, 218 files (475 MB), in 53 s. So the `-ni -q -r 44100 -T wav -O s16 -F` flags work on FluidSynth 2.4.8.
- **WAV check**: compared against a Windows render of the same soundfont (`DS_SOUNDFONT=GeneralUser-GS.sf2`, FluidSynth 2.6.3). All 189 WAVs exist on both sides with the same rate (44,100 Hz), channels (2) and length. For the 175 non-silent files: median sample correlation 0.9957, 152 files at 0.99 or more, 169 at 0.9 or more (lowest DM05_1B 0.47, with RMS 1541 vs 1479: probably modulation or voice-order differences between versions). The Linux/Windows RMS ratio stays within 0.945-1.001. The other 14 files are short intros that are silent on both.
- **Fixes**:
  - `find_fluidsynth` looks only for this system's binary name. Before, a WSL build used the shared `ROOT/fluidsynth/bin/fluidsynth.exe`. Now it gets `None` there, and Windows still finds the `.exe`.
  - With no FluidSynth on Linux/macOS, `fetch_fluidsynth.py` (run by `install.py`) prints the install command (`install_command()`: brew/apt/dnf/pacman/zypper), checked: `... for General MIDI music install it (sudo apt install fluidsynth) and build again`. It also skips the useless 32 MB soundfont download.
  - README now says Linux was tested and macOS was not.
- **Not done**: a full Linux `install.py` build plus the in-game `music_sound` scenario on Linux. That needs a Linux GemRB, which [platform-support](/project/platform-support.md) covers. The Windows `music_sound` run is the receipt; Windows behaviour is unchanged.
