---
type: task
title: 'Installer: player defaults (per-user game folder, shortcut, auto-detected Dark Sun folders)'
description: 'install.py writes the game to a per-user folder instead of dsport/build, makes a desktop/Start-menu shortcut running gemrb -c <cfg>, and finds GOG and Steam Dark Sun installs itself.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/gamedirs.py]
tags: [installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T15:00:00Z
---

# Installer: player defaults

**Opened (user, 2026-12-10)**, from the install plan: one release, one installer run, own copies of the games, a stock GemRB.

## Do
- Default `--out` for a player: a per-user folder (Windows `%LOCALAPPDATA%\Dark Sun for GemRB`, Linux `$XDG_DATA_HOME/dsport`, macOS `~/Library/Application Support/dsport`); the dev checkout keeps `dsport/build` (`paths.OUT`).
- A launcher: Windows `.lnk` on the desktop and in the Start menu, Linux `.desktop` file, macOS a small `.command` or app wrapper; each runs `<gemrb binary> -c <out>/<cfg>`.
- Auto-detect DS1 and DS2: GOG (registry `HKLM\SOFTWARE\WOW6432Node\GOG.com\Games\<id>`, default folders), Steam (`libraryfolders.vdf`, the "Dark Sun Series" layout from [installer-steam-layout](/tasks/installer-steam-layout.md)); `--source` / `--ds2` still override.
- Re-running the installer updates the game in place and keeps the saves.

## Done when
On a machine with GOG or Steam Dark Sun, `install.py` with no path options finds the games and GemRB, writes the game to the per-user folder and a working shortcut (checked on Windows; Linux/macOS paths at least unit-tested).
