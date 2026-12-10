---
type: task
title: 'Installer: check the launchers where players see them (desktop, Start menu, Linux/macOS)'
description: 'The user starts the game once from the real desktop and Start-menu shortcuts a player install makes (agents may not show the game); try the .desktop / .command launchers on Linux and macOS.'
status: draft
task_state: proposed
priority: 5
size: S
parent: installer-player-defaults
depends_on: []
touches: [tools/shortcut.py, tools/install.py]
tags: [installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T18:00:00Z
---

# Installer: check the launchers where players see them

**Why**: [installer-player-defaults](/tasks/installer-player-defaults.md) proved a no-.git release install end to end on Windows: per-user folder (`DS_USER_DIR` pointed into `build/`), the .lnk (put in a test folder by `DS_SHORTCUT_DIR`) and its exact command line run with SDL dummy video got past the cache and loaded the game files. What an agent cannot do: write to the real desktop / Start menu (auto-mode guard) or open the game visibly (claude_guard.py). The Linux/macOS launchers are only unit-tested (`shortcut.py --selftest`).

## Do
- User: run `install.py` from an unpacked release with no path options; double-click the desktop and the Start-menu "Dark Sun - Shattered Lands (GemRB)" shortcut; the game should open at the start menu.
- On Linux (and macOS if available): the `.desktop` entry shows in the menu and starts GemRB; the `.command` file runs from Finder.

## Done when
Each launcher started the game at least once on its OS, or the gaps are written down here.
