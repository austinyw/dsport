---
type: task
title: 'Installer: Dark Sun icons on the game shortcuts'
description: 'The desktop and Start-menu shortcuts show the GemRB icon; give each game the Dark Sun icon from the player''s own GOG or Steam install (both stores ship the same .ico).'
status: draft
task_state: done
parent: installer-player-defaults
priority: 3
size: S
depends_on: []
verify_none: 'installer launchers only, no game behaviour; checked by gamedirs.py and shortcut.py --selftest (reads the .lnk icon back)'
touches: [tools/shortcut.py, tools/gamedirs.py, tools/install.py]
tags: [installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T19:30:00Z
---

# Installer: Dark Sun icons on the game shortcuts

**User request (2026-12-17):** replace the shortcuts' picture with a Dark Sun icon, from the original installs if they have one.

**Why:** `shortcut.py` sets no icon, so Windows takes the one in the target, `gemrb.exe`, and DS1 and DS2 look the same. The Linux `.desktop` file has no `Icon=` line.

## Icons in the original installs (checked 2026-12-17 on the user's PC)
Each game has its own icon, and the GOG and Steam files are byte-identical (SHA-256 compared). Sizes in each: 16, 32, 48 and 256 px.

| Game | Picture | GOG, in the game folder | Steam, in `Dungeons & Dragons Dark Sun Series` | SHA-256 starts | Bytes |
|---|---|---|---|---|---|
| DS1 | gladiator in front of the sun | `goggame-1432723859.ico` | `games\Dark Sun-ENG\game.ico` (also `Dark Sun-GER`) | `4d87216b922e961d` | 225545 |
| DS2 | masked figure, arms raised, red desert | `goggame-1432903719.ico` | `games\Dark Sun 2\game.ico` | `49b8c1c3c991da8a` | 197545 |

Not Dark Sun pictures, do not use: GOG `gog.ico` and `support.ico` (by name; not opened), Steam `Launcher\appico.ico` (a gold "G") and the Steam client's own library icon (32 px "D").

## Do
- `gamedirs.py`: find the icon from the game's data folder: `goggame-<GOG_IDS[game]>.ico` beside the data (GOG), `game.ico` two levels up (Steam); `cd_file` already looks in both places. None when it is missing (an original CD copy).
- `install.py` copies it beside the cfg (e.g. `darksun-ds1.ico`) and passes it to `shortcut.make`. Copied, so the shortcut keeps its picture when the original game is moved or uninstalled.
- Windows: set the .lnk's `IconLocation`. Linux: `Icon=<absolute path>`; write a PNG of the 256 px image if a desktop does not show an .ico.
- macOS: nothing here; a `.command` file has no icon field. [mac-launcher-app-bundle](/tasks/mac-launcher-app-bundle.md) replaces it with an `.app` that uses the icon found here.
- No icon found: make the shortcut as today, with no error.
- Never put the store's .ico in the repo or the release zip: it is the store's file, taken from the player's own install at install time.
- Running the installer again must update a shortcut that already exists.

## Done when
- `gamedirs.py --selftest` finds the icon in a fake GOG and a fake Steam layout, and returns None without one.
- `shortcut.py --selftest` reads `IconLocation` back from a real .lnk, checks the `Icon=` line, and covers the no-icon case.
- The icon is found in the user's real GOG and Steam installs of both games.
- The user sees the two icons on the desktop after running the installer again (Windows may show the old picture until its icon cache refreshes).

## Result (2026-12-17): built and checked by the agent; the user's look at the desktop is open
- `gamedirs.icon` finds the icon in all four real installs: `E:\Games\Dark Sun\goggame-1432723859.ico`, `E:\Games\Dark Sun 2\goggame-1432903719.ico`, Steam `Dark Sun-ENG\game.ico` and `Dark Sun 2\game.ico`; its selftest covers a fake GOG and Steam layout, and none.
- `install.py --stage b --shortcut` run for real for both games (DS1 from GOG, DS2 from Steam; launchers in a test folder through `DS_SHORTCUT_DIR`): `darksun-ds1.ico` / `darksun-ds2.ico` beside the cfg have the SHA-256 of the table above, and the icon the Windows shell gives for each .lnk (`SHGetFileInfo`, 32 px) is the gladiator / the masked figure.
- `shortcut.py --selftest` (Windows and WSL Ubuntu) reads `IconLocation` back from a real .lnk: without an icon `,0` (as before), then a second run on the same .lnk sets it.
- Linux: `Icon=` names a `.png` (the icon theme spec lists PNG, SVG and XPM, not ICO): the .ico's 256 px image is already a PNG, stored at 4, 8 and 32 bits; `ico_png` takes the 32-bit one (Pillow opens the 4-bit one). Not seen on a real Linux desktop.
- A run that no longer finds the original game keeps the icon an earlier run copied.
- macOS gap: the `.command` keeps the plain script icon ([installer-mac-command-icon](/tasks/installer-mac-command-icon.md), proposed).

## Open for the user
After this is merged, in a PowerShell window (rebuilds both games, about 10 minutes; saves are kept):

```powershell
cd D:\Downloads\gemrb\dsport
.\.venv\Scripts\python.exe tools\release\make_release.py 0.0.0-icontest --test-gemrb D:\Downloads\gemrb\gemrb-build\ship-install
Expand-Archive build\release\dsport-0.0.0-icontest-windows.zip build\release\unpacked -Force
& "build\release\unpacked\dsport-0.0.0-icontest-windows\install.exe" --gemrb "D:\Downloads\gemrb\gemrb-build\ship-install"
```

Do the two desktop shortcuts and their Start-menu entries show the gladiator (DS1) and the masked figure (DS2)? If the old picture is still there, press F5 on the desktop or sign out and in (Windows' icon cache). Yes: set this task `done`.

## User answer (2026-12-19)
The user ran the release installer from "Open for the user": the Windows shortcuts show the Dark Sun icons as intended. Done. The Linux `Icon=` PNG is still unseen on a real desktop; it is covered by the Linux launcher check in `work/linux-checks/2-launchers.txt` ([installer-launchers-real-check](/tasks/installer-launchers-real-check.md)).
