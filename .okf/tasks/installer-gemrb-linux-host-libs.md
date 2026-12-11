---
type: task
title: 'Installer: name the host libraries a Linux GemRB AppImage lacks'
description: 'After fetching or finding the AppImage, run ldd on usr/bin/gemrb and tell the player which host libraries (libasound.so.2, libjack.so.0) to install, instead of the game failing at launch.'
status: draft
task_state: proposed
parent: installer-gemrb-linux-fetch
priority: 6
size: S
depends_on: []
touches: [tools/gemrb_fetch.py, tools/install.py]
tags: [installer, gemrb, linux]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Installer: name the host libraries a Linux GemRB AppImage lacks

**From installer-gemrb-linux-fetch (2026-12-11):** the official 0.9.5 AppImage is not self-contained: `usr/bin/gemrb` links the host's `libasound.so.2` and `libjack.so.0` (the latter through its fluidsynth). In bare WSL Ubuntu both were missing and `AppRun` died with `error while loading shared libraries: libjack.so.0`. A desktop usually has ALSA, but JACK's library is not always installed (it comes with `libjack-jackd2-0` / `pipewire-jack`). Today the install succeeds and the player only sees the loader error when the launcher starts.

**Justification:** Linux is a supported end-user platform ([platform-support](/project/platform-support.md)); a player should get a clear "install libjack-jackd2-0 (Debian/Ubuntu) / jack-audio-connection-kit or pipewire-jack (Fedora) / jack2 or pipewire-jack (Arch)" message at install time, not a cryptic loader error.

## Do
- In `gemrb_fetch` (Linux only), run `ldd <root>/usr/bin/gemrb` and collect `=> not found` lines; `install.py` prints them with the package names per distribution family, without failing the install (the player may install them afterwards).
- Check in WSL (which lacks both) that the message names `libasound.so.2` and `libjack.so.0`, and that it is silent once they are on `LD_LIBRARY_PATH`.
