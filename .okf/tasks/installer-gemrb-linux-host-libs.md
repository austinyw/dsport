---
type: task
title: 'Installer: name the host libraries a Linux GemRB AppImage lacks'
description: 'After fetching or finding the AppImage, run ldd on usr/bin/gemrb and tell the player which host libraries (libasound.so.2, libjack.so.0) to install, instead of the game failing at launch.'
status: draft
task_state: done
parent: installer-gemrb-linux-fetch
priority: 6
size: S
depends_on: []
touches: [tools/gemrb_fetch.py, tools/install.py]
tags: [installer, gemrb, linux]
verify_none: installer-only Linux message (gemrb_fetch.py --selftest covers it); no game file or scenario changes, the gate runs because tools/ changed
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

## Progress (2026-12-12)
- Done: `gemrb_fetch.missing_host_libs(root)` (Linux only) runs `ldd` on `usr/bin/gemrb` (an AppImage tree; else the layout's binary) and returns the `=> not found` sonames; `host_libs_hint()` names the package per family (`HOST_LIB_PACKAGES`: Debian/Ubuntu, Fedora, Arch; unknown libraries named without one). `install.py` prints it after the `done:` launch line, never failing. Selftest covers the parse (bare-WSL ldd text) and the hint; `gemrb_fetch.py --selftest` passes.
- Checked in WSL Ubuntu: `missing_host_libs` on a stand-in tree (`/bin/ls` as `usr/bin/gemrb`) runs ldd and returns `[]`, hint silent.
- Not done: the real-AppImage check. Fetching the AppImage inside WSL (`DS_USER_DIR=/tmp/dsu python3 tools/gemrb_fetch.py --fetch`) was denied by the unattended worker's permission classifier, and no unpacked Linux AppImage is kept on this PC.

## Open question for the user
Allow (or run yourself) the WSL check: in WSL, from `tools/`, `DS_USER_DIR=/tmp/dsu python3 gemrb_fetch.py --fetch`, then `DS_USER_DIR=/tmp/dsu python3 -c "import gemrb_fetch as g; print(g.host_libs_hint(g.missing_host_libs(g.fetched_root())))"`: it should name `libasound.so.2` and `libjack.so.0` with packages, and print nothing with both debs' libs (`apt download libjack-jackd2-0 libasound2t64` + `dpkg -x`) on `LD_LIBRARY_PATH`. If it passes, set `task_state: done`.

## Result (user, WSL Ubuntu "resolute", 2026-12-12)
- Real official AppImage fetched with `gemrb_fetch.py --fetch`; the hint named `libasound.so.2` and `libjack.so.0` with the Debian/Ubuntu, Fedora and Arch packages, plus the closing "install them, then launch" line.
- `apt download libjack-jackd2-0 libasound2t64` (1.9.22~dfsg-5build1, 1.2.15.3-1ubuntu1.3), `dpkg -x` into `/tmp/hostlibs/root`, rerun with `LD_LIBRARY_PATH=/tmp/hostlibs/root/usr/lib/x86_64-linux-gnu`: empty output (no further missing libraries). Done.
