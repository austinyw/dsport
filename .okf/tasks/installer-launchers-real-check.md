---
type: task
title: 'Installer: check the launchers where players see them (desktop, Start menu, Linux/macOS)'
description: 'Run install.py from an unpacked release (no .git) and confirm the desktop and Start-menu shortcuts start the game; try the .desktop / .command launchers on Linux and macOS.'
status: draft
task_state: proposed
priority: 5
size: S
parent: installer-player-defaults
depends_on: [installer-player-defaults]
touches: [tools/shortcut.py, tools/install.py]
tags: [installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T18:00:00Z
---

# Installer: check the launchers where players see them

**Why**: [installer-player-defaults](/tasks/installer-player-defaults.md) checked the Windows .lnk in a build folder (made by `shortcut.make(..., dirs=[...])`, started through the shell, GemRB 0.9.5 loaded the game); the auto-mode guard refused writing to the real desktop from an unattended worker, and the Linux/macOS launchers are only unit-tested (`shortcut.py --selftest`).

## Do
- From an unpacked release (or a copy of `tools/` without `.git`), run `install.py` with no path options; check `%LOCALAPPDATA%\Dark Sun for GemRB` holds the game, and that the desktop and Start-menu "Dark Sun - Shattered Lands (GemRB)" shortcuts start it. Re-run and check a save survives.
- On Linux (and macOS if available): the `.desktop` entry shows in the menu and starts GemRB; the `.command` file runs from Finder.

## Done when
Each launcher started the game at least once on its OS, or the gaps are written down here.
