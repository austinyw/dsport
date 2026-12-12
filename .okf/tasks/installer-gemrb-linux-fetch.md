---
type: task
title: 'Installer: fetch GemRB''s Linux AppImage when none is found'
description: 'Pin gemrb-linux-v0.9.5.AppImage in gemrb_fetch.ASSETS and fetch + unpack it like the Windows/macOS releases, so a Linux player needs no manual step.'
status: draft
task_state: done
verify_none: 'installer path, not reachable from a gate scenario: gemrb_fetch.py --selftest plus a real fetch, unpack, find() and headless launch of the DS1 build in WSL (see Result)'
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

**Result (2026-12-11):** `ASSETS['0.9.5']['linux']` pins `gemrb-linux-v0.9.5.AppImage` (29215224 bytes, SHA-256 `767e5a5b…6b657`; a fresh download's MD5 `0d4286826a6b89a4daa6c3fc11aadb3e` and SHA-1 `062c176f…3e` match SourceForge's file listing). On Linux x86_64 `fetch` chmods it +x and unpacks it with its own `--appimage-extract` (shared `_appimage_tree`, also used by `extract_appimage`) into `user_data_dir()/gemrb/0.9.5`; other Linux architectures get the manual hint. Checked in WSL Ubuntu: `DS_USER_DIR=/tmp/dsfetch python3 tools/gemrb_fetch.py --fetch` downloaded, verified and unpacked it (`AppRun`, `usr/share/gemrb` with GUIScripts/demo/override/unhardcoded), `--find` then reports `found 0.9.5 in /tmp/dsfetch/gemrb/0.9.5`. Launch: with `libasound.so.2` **and `libjack.so.0`** (the AppImage needs both from the host; taken from Ubuntu debs by `apt download` + `dpkg -x`), `AppRun -c` the built `darksun-ds1.cfg` rewritten to Linux paths ran headless (`SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software ALSOFT_DRIVERS=null`) for 60 s to `Loading Script Start` and the title music; its only error, `Couldn't find 'randitem.2da'`, also appears in Windows logs. `--selftest` passes on Windows.
