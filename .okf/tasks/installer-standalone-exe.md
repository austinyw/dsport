---
type: task
title: 'Installer: package install.py with its Python so players need no Python'
description: 'Freeze install.py and the tools it imports (numpy, Pillow) into a standalone installer for Windows (exe), and the equivalent for Linux and macOS, so a player needs only the release zip, their Dark Sun copies and GemRB.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/release/]
verify: [start_menu, ds2_new_game]
tags: [installer, release]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T15:00:00Z
---

# Installer: package install.py with its Python

**Opened (user, 2026-12-10)**, from the install plan: players should not have to install Python, numpy or Pillow.

## Do
- Freeze `install.py` (PyInstaller or similar; record the choice and its licence) with everything it imports from `tools/` plus numpy and Pillow; one-folder build (faster start, fewer antivirus false positives than one-file).
- Data files the converter reads at run time (tables, templates, `gemrb/` sources) are found beside the exe, not through the checkout's `paths.CHECKOUT`.
- Build script in `tools/release/`; Windows first, Linux and macOS builds noted or filed if they need their own machines/CI.
- Check: the frozen installer on a clean Windows user account with no Python converts DS1 and the result plays a smoke scenario.

## Done when
The frozen Windows installer converts DS1 (and DS2 once [installer-ds2](/tasks/installer-ds2.md) lands) on a machine without Python.

## Result (2026-12-10)
Done: `tools/release/freeze_installer.py` builds `build/release/dsport-installer-windows/` (`install.exe` + `_internal/` from PyInstaller 6.22.3, one-folder, GPL-2.0 with the bootloader exception, so no terms on the app; numpy BSD-3, Pillow MIT-CMU) with `tools/`, `gemrb/`, `COPYING`, `LICENSES/`, `README.md` copied beside it. The tools stay `.py` (the build reads them, `install.py` starts `dump_records.py` by `sys.executable`, Stage B spawns workers): `tools/release/frozen_main.py` runs `tools/install.py`, or any `*.py` passed first, so the exe acts as Python for them; `paths.CHECKOUT` is the release folder. PyInstaller lives in its own uv venv (`build/freeze/venv`), `.venv` is untouched. Documented in [the pipeline page](/pipeline/plaintext-sources-pipeline.md) ("Frozen installer").

Checks (Windows, Python/venv/uv dirs removed from PATH, `PYTHON*`/`VIRTUAL_ENV`/`DS_*` unset, `DS_USER_DIR` in `build/`):
- probe script through `install.exe`: `sys.frozen` True, `sys.path` = script dir + `_internal` only, numpy 2.5.5 and Pillow 13.0.0 from `_internal`.
- `install.exe --game ds1 --source <GOG DS1> --gemrb ship-install --out build/frozen-out --work build/frozen-work --no-shortcut --fluidsynth <ROOT>/fluidsynth/...`: exit 0, 3 m 43 s, music via FluidSynth + gm.dls (the worker pool ran); `harness.py --stale-ok start_menu` with `DS_OUT=build/frozen-out`: PASS.
- same for `--game ds2 --ds1 <DS1>`: exit 0, 5 m 21 s; `ds2_new_game`: PASS (4/4).
Not checked: a clean Windows account / PC that never had Python (left to [installer-frozen-clean-account](/tasks/installer-frozen-clean-account.md)); Linux/macOS freezes need those OSes ([multi-platform-builds](/tasks/multi-platform-builds.md)). Found: a release fetches FluidSynth to the folder above the release ([installer-fluidsynth-user-dir](/tasks/installer-fluidsynth-user-dir.md)).
