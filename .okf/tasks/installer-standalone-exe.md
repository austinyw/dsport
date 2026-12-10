---
type: task
title: 'Installer: package install.py with its Python so players need no Python'
description: 'Freeze install.py and the tools it imports (numpy, Pillow) into a standalone installer for Windows (exe), and the equivalent for Linux and macOS, so a player needs only the release zip, their Dark Sun copies and GemRB.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/release/]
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
