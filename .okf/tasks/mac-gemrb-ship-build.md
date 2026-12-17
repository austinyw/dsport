---
type: task
title: 'macOS: a ship GemRB build for testing on the Mac'
description: 'The official 0.9.5 arm64 macOS release cannot start on the test Mac (built for macOS 26, links Homebrew sdl2_mixer, no Python GUI engine); give the user a script that builds ship on the Mac with Homebrew, for the installer to use with --gemrb.'
status: draft
task_state: open
parent: installer-launchers-real-check
priority: 2
size: M
depends_on: []
touches: [tools/release/]
tags: [installer, macos, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T20:00:00Z
---

# macOS: a ship GemRB build for testing on the Mac

**From the user's launcher check (2026-12-12):** the Mac (macOS 15.6.1, arm64, Homebrew at `/opt/homebrew`, per `gemrb-build\mac-music-check\mac_check.log`) got the official `gemrb-macos-arm64-v0.9.5.zip`. Starting it: `SDLAudio.so` fails to load (`Library not loaded: /opt/homebrew/opt/sdl2_mixer/lib/libSDL2_mixer-2.0.0.dylib`, "built for macOS 26.0 which is newer than running OS"), no `Contents/Resources/plugins`, then `Unable to initialize core: Missing GUI Script Engine` (the Python plugin did not load either). That release is not self-contained and needs macOS 26, so it cannot be the test GemRB; and 0.9.5 is not the target anyway ([installer-test-gemrb-ship](/tasks/installer-test-gemrb-ship.md)).

**Why:** until 0.9.6 ships macOS builds, a Mac test of the player path needs `ship` (upstream master + merged fixes) built on that Mac. The port never distributes it (never-ship-own-gemrb): it is a test tool for the user's Mac only.

The user will update the Mac's macOS (2026-12-12), which lifts the "built for macOS 26" error. The missing libraries are not a 0.9.5 defect: official macOS builds (and a ship build made with Homebrew) link Homebrew formulas by path, so the installer installs them ([installer-gemrb-macos-brew-deps](/tasks/installer-gemrb-macos-brew-deps.md)). This task is only about running ship instead of 0.9.5 until 0.9.6 is released.

## Do
- A script the user runs once on the Mac (e.g. `tools/release/mac_build_gemrb.sh`, pasteable one-liner to start it): `brew install cmake sdl2 sdl2_mixer python openal-soft libvorbis libpng freetype` (check ship's `INSTALL`/CI for the real list), get the `ship` tree (a source tarball made here with `git archive`, since the repo has no remote), configure and build, and print the `.app` path to pass to `install --gemrb`. The installer refuses a plain 0.9.5: write the ship commit hash on the first line of `SOURCE.txt` in the folder passed as `--gemrb` (`gemrb_fetch.source_commit`; `gemrb_build.py` does this on Windows).
- Check the built bundle loads Python and SDLAudio (its log has no `Cannot Load` / `Missing GUI Script Engine`) before the user retries the launcher.
- Write the Mac build steps and the 0.9.5 release's defects into the platform-support concept.

## Done when
The user ran the script and the built ship GemRB starts the DS1 install on the Mac (the result written here); the launcher itself is [mac-launcher-cocoa-defaults](/tasks/mac-launcher-cocoa-defaults.md).
