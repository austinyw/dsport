---
type: task
title: 'Installer (macOS): find the Homebrew libraries GemRB links and install the missing ones'
description: 'Official macOS GemRB builds link Homebrew libraries by absolute /opt/homebrew/opt/<formula> paths (Python, SDL2_mixer, freetype, libpng, libvorbis) and need the macOS version they were built for; install.py reads the bundle load commands, brew-installs missing formulas, and checks the macOS version.'
status: draft
task_state: open
parent: installer-launchers-real-check
priority: 2
size: M
depends_on: []
touches: [tools/gemrb_fetch.py, tools/install.py]
tags: [installer, macos, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T21:00:00Z
---

# Installer (macOS): GemRB's Homebrew libraries

**From the user's launcher check (2026-12-12):** the official 0.9.5 arm64 build failed on the Mac with `Library not loaded: /opt/homebrew/opt/sdl2_mixer/...` and `Missing GUI Script Engine`. User: "it seems like the installer should check to see if those things are installed and install them if not."

**Evidence (2026-12-12):** `gemrb-macos-arm64-v0.9.5.zip` (SHA-256 matches `gemrb_fetch.ASSETS`), Mach-O load commands read with a small parser (no otool on Windows):
- Every binary has `LC_BUILD_VERSION` minos **26.0** (Cirrus CI build, rpaths into `/private/var/folders/.../cirrus-ci-build`).
- Bundled in `Contents/Frameworks`: only `libgemrb_core`, `libSDL2`, `libSDL2_mixer`.
- Linked from Homebrew by absolute path: `GUIScript.so` -> `/opt/homebrew/opt/python@3.14/Frameworks/Python.framework`; `SDLAudio.so` -> `/opt/homebrew/opt/sdl2_mixer` (not its bundled copy); `TTFImporter.so` -> `freetype`; `PNGImporter.so` -> `libpng`; `OGGReader.so` -> `libvorbis`; the bundled SDL2_mixer -> `sdl2`, `flac`, `fluid-synth`, `game-music-emu`, `libxmp`, `mpg123`, `opusfile`, `wavpack`, `libvorbis`.
So a player needs Homebrew (Apple Silicon prefix `/opt/homebrew`) and those formulas, whatever the GemRB version, unless upstream changes its packaging. The Python formula is pinned per build (3.14 here), so read it from the binary; never hard-code it.

## Do
- `gemrb_fetch` (darwin): read the load commands of `Contents/MacOS/gemrb`, `Contents/PlugIns/*.so` and `Contents/Frameworks/*.dylib` (pure Python, thin or fat arm64/x86_64); collect `/opt/homebrew/opt/<formula>/...` and `/usr/local/opt/<formula>/...` paths that do not exist; map them to formula names.
- Missing formulas with `brew` present: run `brew install <formulas>` (say what and why first; the installer already uses brew for fluidsynth, `fetch_fluidsynth.install_hint`). No brew: stop with the one-line Homebrew install hint plus the formula list.
- minos newer than the running macOS (`platform.mac_ver()`): stop with "this GemRB needs macOS <minos>"; no workaround.
- The same check for a `--gemrb` bundle the user built (mac-gemrb-ship-build), which links Homebrew the same way.
- Selftest on a synthetic Mach-O (thin + fat) and the formula mapping; the platform-support concept gets the dependency list.

## Done when
Selftest passes; on the user's Mac the installer names and installs the missing formulas and the GemRB log has no `Cannot Load` / `Missing GUI Script Engine` (result written here).
