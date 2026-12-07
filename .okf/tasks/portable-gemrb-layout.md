---
type: task
title: 'Install/build: find GemRB in its Linux and macOS layouts'
description: 'install.py, paths.py and the cfg writer assume the Windows zip (one folder with gemrb.exe, plugins/, GUIScripts/, demo/); accept the split layouts of an installed GemRB on Linux and the macOS app bundle.'
status: draft
task_state: done
forced: 'session.py finish --force by the user, 2026-12-07: verifier passed; the only suite failures are the known DS2 D2RG44 load timeouts (ds2-temple-creature-script-size, ds2-d2rg44-load-hang)'
verify_none: install/cfg layout detection, no game change; checked with fake Linux/opt/macOS/Windows GemRB trees (build/layouttest) and a hash-identical Windows DS1/DS2 build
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

## Result (2026-12-06)
- `paths.gemrb_layout(root)` returns `(binary, plugins, data)` for GemRB's CMake layouts (`cmake/Helpers.cmake` `CONFIGURE_DIRECTORY_LAYOUT`, `gemrb/CMakeLists.txt`): home (Windows), fhs (`bin/gemrb`, `lib[64]/gemrb/plugins`, `share/gemrb`), opt (`lib/plugins`, `share`), bundle (`gemrb.app/Contents/{MacOS/gemrb,PlugIns,Resources}`, the `.app` or its parent folder). `GEMRB_BIN` / `GEMRB_PLUGINS` / `GEMRB_DATA` take `$DS_GEMRB_BIN` / `_PLUGINS` / `_DATA` overrides; `DEMO = GEMRB_DATA/demo`.
- `build_game.write_cfgs` writes `GemRBPath=GEMRB_DATA`, `PluginsPath=GEMRB_PLUGINS`; `deploy_guiscripts` reads `GEMRB_DATA/GUIScripts`. `install.py` checks binary, plugins and the data folders, and prints the launch command quoted for the OS.
- Checked: fake trees for linux, linux64, opt, mac (`gemrb.app`), mac parent folder (`GemRB.app`), win all pass `install.verify_gemrb` and give the right cfg lines; a tree without its plugins folder is refused, naming it. Windows: `build/ds1` (5556 files) and `build/gui` (83) hash-identical to main's build at the same base commit except the runtime `GemRB.log`; cfg `GemRBPath`/`PluginsPath` lines unchanged; `harness.py --all` 137/137.
- Not checked: a real Linux or macOS GemRB (step 2 of [multi-platform-builds](/tasks/multi-platform-builds.md)).
- DS2 suite gate blocked: `harness.py --all --ds2` gave 19/21 three times (06:50-07:40), `ds2_death_give` (282 s) and `ds2_journal_end` (402 s) "no done event" while GemRB was still at `Loading actors` for D2RG44 (9-16 `gemrb.exe` running). That is [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md) (needs-user; pitfalls.md "travels to D2RG44"). Not this change: `build/ds2` (6924 files) and `build/gui-ds2` (83) are hash-identical to main's build except the runtime `GemRB.log`, `gemrb_console.txt`, `gemrb_path.txt`. The DS1 receipt passes (137/137). After merging main (f2c461a8, main's `receipt.py` had changed the receipt key): DS1 137/137 again; DS2 18/21, the same two plus `ds2_allegiance` "timeout" at 63 s (pitfalls.md "A DS2 baseline that loses scenarios", machine load).

## Open questions for the user
1. Merge with `session.py finish portable-gemrb-layout --force "DS2 game byte-identical to main; only the D2RG44 load timeouts fail"`, or wait until [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md) / [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) lands and rerun `harness.py --all --ds2` in this worktree?
