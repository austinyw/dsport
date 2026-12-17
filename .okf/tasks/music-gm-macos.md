---
type: task
title: 'Music: check the FluidSynth GM render on macOS'
description: 'The General MIDI music route has been checked on Windows and Linux (music-gm-posix) but not on macOS: check that Homebrew fluidsynth is found, GeneralUser GS is fetched, and the build renders DS1 music with it.'
status: draft
task_state: done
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

## Needs user (2026-12-11)
A worker (Windows only) cannot run this: no Mac is reachable. What it checked from the code instead:
- `find_fluidsynth()` (`tools/music.py:642`) tries `$DS_FLUIDSYNTH`, then `ROOT/fluidsynth/bin/fluidsynth`, then `shutil.which('fluidsynth')`. It does **not** look in Homebrew's prefixes (`/opt/homebrew/bin` on Apple Silicon, `/usr/local/bin` on Intel). From Terminal.app (login shell, `brew shellenv` in the profile) PATH has them; from a launcher or IDE that does not source the profile it may not, and the build then falls back to OPL2 music without error (the log says `music: OPL2 model (...)`).
- `install_command()` (`tools/fetch_fluidsynth.py:47`) prints `brew install fluidsynth` on `darwin`. No change needed.

**Question for the user: can you run this on a Mac?** In Terminal, from the dsport checkout (DS1 data set up as for a normal install):
```
brew install fluidsynth
python3 tools/fetch_fluidsynth.py          # expect: music renderer: fluidsynth=/opt/homebrew/bin/fluidsynth soundfont=.../GeneralUser-GS.sf2
python3 tools/music.py 2 mac_dm02.wav       # expect: track 2 GM (GeneralUser-GS.sf2): ... s
fluidsynth --version | head -1
```
Then bring back the printed lines and `mac_dm02.wav`. A worker renders the same track on Windows with `DS_SOUNDFONT=<GeneralUser-GS.sf2>` and compares (rate, channels, length, correlation, as in music-gm-posix). If you also run the full `install.py`, the build log line `music: General MIDI via ...` is the end-to-end check. If you build from something other than Terminal and it says `OPL2 model`, the Homebrew-prefix fallback in [music-gm-macos-apply](/tasks/music-gm-macos-apply.md) is needed.

## Result (2026-12-12): done
Run by the user on 2026-12-12 with `mac_check.sh` (bundle `D:\Downloads\gemrb\gemrb-build\mac-music-check\`: music.py, gff.py, voc.py, paths.py, fetch_fluidsynth.py, DS1 RESOURCE.GFF + STDPATCH.AD; log `mac_check.log` and `mac_dm02.wav` there):
- macOS 15.6.1, arm64 (Apple Silicon); `brew install fluidsynth` gave FluidSynth 2.6.3 at `/opt/homebrew/bin/fluidsynth`; system Python 3.9.6 in a venv with numpy (the tools run on 3.9).
- `fetch_fluidsynth.py`: downloaded GeneralUser GS to `~/Library/Application Support/dsport/fluidsynth/` and printed `music renderer: fluidsynth=/opt/homebrew/bin/fluidsynth soundfont=.../GeneralUser-GS.sf2`.
- `music.py 2 mac_dm02.wav`: `track 2 GM (GeneralUser-GS.sf2): 82.7 s, peak 25286`.
- Against a Windows render of the same track (`DS_SOUNDFONT=GeneralUser-GS.sf2`, FluidSynth 2.6.3): same rate 44,100 Hz, 2 channels, 3,645,600 frames, peak 25286, RMS 1719; sample correlation 1.0, largest sample difference 49 of 32767 (the files differ byte for byte: rounding).
- **Homebrew off PATH** (`env -i HOME=$HOME PATH=/usr/bin:/bin`, as a launcher or IDE may start the build): `track 2 OPL2: 82.7 s` with no warning. So the Homebrew-prefix fallback is needed.
