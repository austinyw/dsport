---
type: task
title: 'Installer: find a Linux GemRB beyond PATH (distro package, AppImage, Flatpak)'
description: 'gemrb_fetch only finds a Linux GemRB through PATH and /usr; detect the distro package layout, a Flatpak and an AppImage, and read their version.'
status: draft
task_state: proposed
parent: installer-fetch-gemrb
priority: 6
size: M
depends_on: []
touches: [tools/gemrb_fetch.py, tools/paths.py]
tags: [installer, gemrb, linux]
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
