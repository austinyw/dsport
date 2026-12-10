---
type: task
title: 'Installer: fetch GemRB''s Linux AppImage when none is found'
description: 'Pin gemrb-linux-v0.9.5.AppImage in gemrb_fetch.ASSETS and fetch + unpack it like the Windows/macOS releases, so a Linux player needs no manual step.'
status: draft
task_state: proposed
parent: installer-gemrb-linux-detect
priority: 6
size: S
depends_on: []
touches: [tools/gemrb_fetch.py]
tags: [installer, gemrb, linux]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T08:00:00Z
---

# Installer: fetch GemRB's Linux AppImage

**From installer-gemrb-linux-detect (2026-12-10):** `find()` already unpacks an AppImage the player has (`extract_appimage`), and the unpacked tree has every data folder the build reads. The parent task's reason for having no Linux `ASSETS` row ("the AppImage has no data folders") no longer holds. A Linux player with no GemRB still only gets a hint.

**Justification:** Linux is a supported end-user platform ([platform-support](/project/platform-support.md)). Windows and macOS players get the release fetched automatically.

## Do
- Add `'linux': ('gemrb-linux-v0.9.5.AppImage', 29215224, '767e5a5b1540dd9e15455a4c2a8fc95eac83ec52134241dfcfba9557dee6b657')` (as downloaded 2026-12-10; check SourceForge's MD5 too), and in `fetch` chmod +x it and call `extract_appimage` instead of `_unpack`.
- Check on a real Linux desktop (it needs the host's `libasound.so.2`), or in WSL after installing it, that `AppRun -c <out>/darksun-ds1.cfg` starts the game.
