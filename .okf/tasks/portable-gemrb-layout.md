---
type: task
title: 'Install/build: find GemRB in its Linux and macOS layouts'
description: 'install.py, paths.py and the cfg writer assume the Windows zip (one folder with gemrb.exe, plugins/, GUIScripts/, demo/); accept the split layouts of an installed GemRB on Linux and the macOS app bundle.'
status: draft
task_state: in-progress
priority: 7
size: S
depends_on: [/tasks/mac-linux-support.md]
touches: [tools/install.py, tools/paths.py, tools/build_game.py]
tags: [platform, install]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T18:00:00Z
---

# Install/build: find GemRB in its Linux and macOS layouts

## Goal
`install.py --gemrb <dir>` works when `<dir>` is the Windows zip folder, a Linux prefix (`/usr`, `/usr/local`, a build's install dir) or `GemRB.app`, and the cfg it writes points at the right binary, plugins and data folders.

## Context
- Audit item 1 in [platform-support](/project/platform-support.md).
- Today: `GEMRB_NEEDS` wants `gemrb.exe`; `write_cfgs()` writes `GemRBPath=GEMRB`, `PluginsPath=GEMRB/plugins`; `paths.DEMO = GEMRB/demo`; `build_game` copies `GEMRB/GUIScripts`.
- The Linux/macOS layouts in the audit come from GemRB's CMake defaults and are unverified: check them against a real install (or GemRB's CMakeLists) first.

## Approach
1. In `paths.py` split `GEMRB` into `GEMRB_DATA` (GUIScripts, demo, unhardcoded, override), `GEMRB_PLUGINS` and `GEMRB_BIN`, detected from the layout, each overridable by an env var; Windows defaults unchanged.
2. `install.py` checks those and prints the launch command for the OS.
3. `write_cfgs()` uses them.

## Done when
Windows builds are byte-identical to before (full scenario run passes), and a fake Linux-layout folder tree passes `install.py`'s verification and yields the right cfg paths.
