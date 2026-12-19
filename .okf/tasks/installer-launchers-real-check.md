---
type: task
title: 'Installer: check the launchers where players see them (desktop, Start menu, Linux/macOS)'
description: 'The user starts the game once from the real desktop and Start-menu shortcuts a player install makes (agents may not show the game); try the .desktop / .command launchers on Linux and macOS.'
status: draft
task_state: needs-user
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

## Agent check (2026-12-11)
What an agent could check, and the gaps:
- **Linux code path on real Linux**: in WSL Ubuntu (Python 3.14.4), `shortcut.make('ds1', '/opt/Gem RB/gemrb', '<home>/.local/share/dsport/darksun-ds1.cfg')` with `DS_SHORTCUT_DIR=build/launch-wsl` wrote `dsport-ds1.desktop` (mode 755): `Exec="/opt/Gem RB/gemrb" -c /home/p/.local/share/dsport/darksun-ds1.cfg`, `Path=/opt/Gem RB`, `Categories=Game;RolePlaying;`. `shortcut.py --selftest` prints `ok` under Linux too.
- **Not checked by an agent**: WSL has no `desktop-file-validate` (installing it needs sudo), no GemRB and no desktop menu, so neither the menu entry nor a launch was tried. No macOS here, so the `.command` file is only selftested. The Windows desktop / Start-menu .lnk cannot be written or opened by an agent (auto-mode guard, claude_guard.py).

## Open for the user
1. Windows: from an unpacked release (or `install.exe`) run the installer with no path options; double-click the desktop and the Start-menu "Dark Sun - Shattered Lands (GemRB)" (and DS2's) shortcut: does the game open at the start menu?
2. Linux (a real desktop, with a GemRB package): after `install.py`, does "Dark Sun - Shattered Lands (GemRB)" show in the applications menu and start the game? Optional: `desktop-file-validate ~/.local/share/applications/dsport-ds1.desktop`.
3. macOS, if available: does `~/Desktop/Dark Sun - Shattered Lands (GemRB).command` start the game from Finder (Gatekeeper may ask once)?
Write each answer here; any failure becomes a fix task.

## User answers (2026-12-12)
Test bundle `gemrb-build\launcher-check\dsport-0.0.0-launchertest-windows.zip` (commit bb17d3ae).
1. **Windows**: installed; the desktop shortcuts start both games. But the install ran the fetched official 0.9.5, not ship (upstream master + our fixes), which is the wrong GemRB to test with (0.9.6+ is assumed for release); the fullscreen switch moved the mouse (fixed on ship). DS2 start menu has no music (`theme.mus` missing). Fix tasks: [installer-test-gemrb-ship](/tasks/installer-test-gemrb-ship.md), [ds2-start-menu-music](/tasks/ds2-start-menu-music.md).
2. **Linux**: not tried.
3. **macOS** (15.6.1 arm64): install finished (`launcher-check\mac_install.log`), but the `.command` gives `zsh: no such file or directory`; its `exec` line by hand opens GemRB's Cocoa launcher window, which ignores `-c` (the wrapper ignores argv on every version), and Launch fails because the official 0.9.5 arm64 build cannot load SDLAudio (Homebrew sdl2_mixer, built for macOS 26) or Python ("Missing GUI Script Engine"). Fix tasks: [mac-launcher-cocoa-defaults](/tasks/mac-launcher-cocoa-defaults.md), [mac-gemrb-ship-build](/tasks/mac-gemrb-ship-build.md).

Stays `needs-user`: see "Still open" at the end.

## Re-check on Windows (2026-12-17, after installer-test-gemrb-ship)
The stale `gemrb\0.9.5` in `%LOCALAPPDATA%\Dark Sun for GemRB` is deleted, so the shortcuts of the 2026-12-12 install do not start until the installer runs again. Build a test bundle, then run the command its README opens with:

```powershell
cd D:\Downloads\gemrb\dsport
.\.venv\Scripts\python.exe tools\release\make_release.py 0.0.0-shiptest --test-gemrb D:\Downloads\gemrb\gemrb-build\ship-install
Expand-Archive build\release\dsport-0.0.0-shiptest-windows.zip build\release\unpacked -Force
& "build\release\unpacked\dsport-0.0.0-shiptest-windows\install.exe" --gemrb "D:\Downloads\gemrb\gemrb-build\ship-install"
```

Then start a game from its desktop shortcut: does switching fullscreen on and off keep the mouse where it was? Saves are kept.

**Answer (user, 2026-12-17): passed.** After the install step, started from a shortcut, the mouse stays where it should when switching between windowed and fullscreen. The user did not say which game or which shortcut (desktop or Start menu). The install was on ship: `darksun-ds1.cfg` and `darksun-ds2.cfg` in `%LOCALAPPDATA%\Dark Sun for GemRB` (written 12:30 and 13:07 that day) both have `GemRBPath=D:\Downloads\gemrb\gemrb-build\ship-install`.

## Still open
- **Windows**: nothing.
- **Linux** (question 2 above): not tried; the only check left in this task.
- **macOS** (question 3): moved to [mac-launcher-cocoa-defaults](/tasks/mac-launcher-cocoa-defaults.md), which asks it again for the rewritten launcher once [mac-gemrb-ship-build](/tasks/mac-gemrb-ship-build.md) is done.

**Linux steps (agent, 2026-12-19):** `work/linux-checks/1-setup.txt` and `2-launchers.txt` (main checkout): GemRB master built from source (a 0.9.5 package is refused since MIN_GEMRB 0.9.6), the repo from `dsport.bundle`, then `install.py --game ds1 --shortcut`.
