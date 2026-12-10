---
type: task
title: 'Installer: find a Linux GemRB beyond PATH (distro package, AppImage, Flatpak)'
description: 'gemrb_fetch only finds a Linux GemRB through PATH and /usr; detect the distro package layout, a Flatpak and an AppImage, and read their version.'
status: draft
task_state: done
parent: installer-fetch-gemrb
priority: 6
size: M
depends_on: []
touches: [tools/gemrb_fetch.py, tools/paths.py]
tags: [installer, gemrb, linux]
verify_none: 'installer path, not reachable from a gate scenario: gemrb_fetch.py --selftest on Windows and in WSL, plus find() in WSL on the real 0.9.5 AppImage and the real Ubuntu debs (see Result)'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T06:00:00Z
---

# Installer: find a Linux GemRB beyond PATH

**From installer-fetch-gemrb (2026-12-10):** Linux has no `ASSETS` row in `tools/gemrb_fetch.py` (GemRB's AppImage carries no data folders the cfg can point at), so a Linux player gets the release URL and a `--gemrb` hint unless `gemrb` is on PATH / under `/usr`.

**Justification:** Linux is a supported end-user platform ([platform-support](/project/platform-support.md)); a player with GemRB from Flatpak or an AppImage should not have to find its folders by hand.

## Do
- Check a real Linux GemRB 0.9.5+ (distro package, Flatpak `org.gemrb.GemRB`, AppImage mounted with `--appimage-extract`) and its fhs layout (`paths.gemrb_layout`).
- Add the found places to `candidates()`; read the version from the core library as on Windows.

## Result (2026-12-10)
Checked in WSL Ubuntu 26.04 against real files (details in [platform-support](/project/platform-support.md), Audit 1, "Linux GemRB found beyond PATH"):
- **AppImage** `gemrb-linux-v0.9.5.AppImage` (SHA-256 `767e5a5b1540dd9e15455a4c2a8fc95eac83ec52134241dfcfba9557dee6b657`): a static build. `find()` now unpacks a GemRB AppImage from `~/Applications`, `~/Downloads`, `~/Desktop`, `~/bin`, `~/.local/bin` or `~` once (its own `--appimage-extract`) into `user_data_dir()/gemrb/<name>`. `paths.gemrb_layout` maps the tree to `AppRun` (launcher) / `usr/lib` (PluginsPath, unused when statically linked) / `usr/share/gemrb`. `version_of` reads `usr/bin/gemrb`. In WSL with `HOME` set to a temporary folder, `find()` returned the unpacked tree as 0.9.5, every `GEMRB_DATA_NEEDS` entry was present, and a second `find()` reused the tree. `AppRun` itself stopped on the host's missing `libasound.so.2` (bare WSL has no ALSA), so the game was never launched on Linux.
- **Debian/Ubuntu package** (0.9.4 in 26.04): binary in `/usr/games` (now handled), but the demo data is stripped (changelog: "Strip out demo assets with unclear license"), so `find()` reports it as "not used" (new `lacks()` check on `GUIScripts/demo`, `demo/dialog.tlk`).
- **Flatpak** `org.gemrb.gemrb`: sandboxed with no filesystem permission, paths are `/app/...`; `find()` reports it, not used. Follow-up: [installer-gemrb-flatpak](/tasks/installer-gemrb-flatpak.md).
- Linux manual hint now points at the AppImage. Selftest has an AppImage-tree and a Debian-tree case. Follow-up for fetching the AppImage: [installer-gemrb-linux-fetch](/tasks/installer-gemrb-linux-fetch.md).
