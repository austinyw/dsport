---
type: task
title: 'Music: apply the macOS FluidSynth check result'
description: 'Once the user has run the macOS check of music-gm-macos, compare the Mac render against a Windows GeneralUser render, update README and the music concept, and add a Homebrew-prefix fallback to find_fluidsynth if the Mac build did not find fluidsynth.'
status: draft
task_state: done
parent: music-gm-macos
depends_on: [/tasks/music-gm-macos.md]
verify: [music_sound, ds2_music_area]
priority: 5
size: S
touches: [tools/music.py, README.md, .okf/conversion/music-conversion.md]
tags: [audio, music, platform]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T07:00:00Z
---

# Music: apply the macOS FluidSynth check result

## Goal
README and `music-conversion.md` say what was verified on macOS, and a Mac build finds Homebrew's fluidsynth even when PATH lacks the Homebrew prefix.

## Justification
README line 14 still says "macOS not tested yet". `find_fluidsynth()` only uses PATH on macOS, and a shell that skips the profile has no `/opt/homebrew/bin` (Apple Silicon) or `/usr/local/bin` (Intel) on it, so the build would quietly fall back to OPL2 music. This waits for the user's Mac run in [music-gm-macos](/tasks/music-gm-macos.md).

## Done when
- The user's `mac_dm02.wav` matches a Windows FluidSynth render of track 2 with `DS_SOUNDFONT=GeneralUser-GS.sf2` in rate, channels and length, with correlation near 1 (the music-gm-posix method).
- README and the concept's General MIDI route name the macOS and FluidSynth versions checked.
- If the Mac build missed fluidsynth outside Terminal: on `darwin`, `find_fluidsynth()` also tries `/opt/homebrew/bin/fluidsynth` and `/usr/local/bin/fluidsynth` after PATH. A unit test with a faked `sys.platform` and paths covers it, and DS1/DS2 still build.

## Needs user (2026-12-12)
A worker claimed this before the Mac check existed. Checked: [music-gm-macos](/tasks/music-gm-macos.md) is still `needs-user` (last change cdfa06b9), and no `mac_dm02.wav` is under `D:\Downloads` or `C:\Users\austi\Downloads`. Nothing to compare yet, so nothing changed in code or docs. Added `depends_on: [/tasks/music-gm-macos.md]` so workers wait for the parent.

**Question for the user:** run the Mac steps in music-gm-macos's "Needs user" section, then put `mac_dm02.wav` and the printed lines (`fetch_fluidsynth.py`, `music.py 2`, `fluidsynth --version`, and whether a build started outside Terminal logged `OPL2 model`) into the parent task, and set both tasks back to `open`.

## Mac check result (user, 2026-12-12): unblocked
The check in [music-gm-macos](/tasks/music-gm-macos.md) is done; its Result has the numbers. For this task:
- The Mac render matches Windows (correlation 1.0), so the README can drop "macOS untested" for the music and name `brew install fluidsynth`.
- **The Homebrew-prefix fallback is needed:** with `/opt/homebrew/bin` off PATH the build fell back to OPL2 silently. Add `/opt/homebrew/bin/fluidsynth` (Apple Silicon) and `/usr/local/bin/fluidsynth` (Intel) to `find_fluidsynth()`'s candidates on darwin, after `shutil.which`, with a selftest or unit check that fakes the prefix.

## Result (2026-12-12): done
- Render match: taken from the user's Mac run in [music-gm-macos](/tasks/music-gm-macos.md)'s Result. macOS 15.6.1 arm64 with Homebrew FluidSynth 2.6.3, compared with a Windows FluidSynth 2.6.3 GeneralUser render of track 2: 44,100 Hz, 2 channels, 3,645,600 frames each, correlation 1.0, largest sample difference 49.
- `find_fluidsynth()` (tools/music.py): on `darwin` it also tries `HOMEBREW_FLUIDSYNTH` (`/opt/homebrew/bin/fluidsynth`, then `/usr/local/bin/fluidsynth`) after PATH. `music.py --selftest` fakes `sys.platform`, `shutil.which`, `paths.FLUIDSYNTH` and `os.path.isfile` across 5 cases (Apple Silicon before Intel, PATH first, none, and no prefix lookup on linux): `music selftest: ok`. With `HOMEBREW_FLUIDSYNTH = []` it reports 2 failures, so the test catches a missing fallback. On Windows the real lookup still returns `D:\Downloads\gemrb\fluidsynth\bin\fluidsynth.exe`.
- README line 14 and the concept's General MIDI route now name macOS 15.6 with FluidSynth 2.6.3, and say the build finds Homebrew's copy off PATH.
