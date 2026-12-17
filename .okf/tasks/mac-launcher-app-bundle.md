---
type: task
title: 'macOS launcher: an .app with the Dark Sun icon instead of the .command file'
description: 'On macOS the installer writes a small .app bundle per game (Info.plist, launch script, .icns from the player''s own store icon) in place of the .command script, so the launcher has an icon and opens no Terminal window.'
status: draft
task_state: open
parent: installer-launchers-real-check
priority: 2
size: S
depends_on: [/tasks/installer-shortcut-icon.md]
verify_none: 'macOS launcher files only, no game behaviour; checked by shortcut.py --selftest, the real launch by the user in mac-launcher-cocoa-defaults'
touches: [tools/shortcut.py, tools/install.py, .okf/project/platform-support.md, .okf/tasks/mac-launcher-cocoa-defaults.md]
tags: [installer, macos]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T20:00:00Z
---

# macOS launcher: an .app with the Dark Sun icon

**User decision (2026-12-17):** replace the `.command` launcher with an `.app`, before the Mac retest, so the launcher is checked once.

**Why:** a `.command` file has no icon field and opens a Terminal window. An `.app` is a plain folder the installer can write without Xcode. It may also avoid the `zsh: no such file or directory` error of the 2026-12-12 check, whose cause was never found; that is not proven.

## Do
- `shortcut.py` on darwin writes `<TITLES[game]>.app`:
  - `Contents/Info.plist` (plistlib): `CFBundleName`, a `CFBundleIdentifier` of our own per game (not `org.gemrb.gemrb`, GemRB's defaults domain), `CFBundlePackageType` `APPL`, `CFBundleExecutable` `launch`, `CFBundleIconFile`, a version.
  - `Contents/MacOS/launch`, mode 755: the script `command_script` makes today (`defaults import`, then the gemrb binary with the GamePath).
  - `Contents/Resources/<name>.icns`, converted from the .ico that [installer-shortcut-icon](/tasks/installer-shortcut-icon.md) finds in the player's install (Pillow may write it; check that the frozen installer has it). No icon found: leave out the file and its plist key.
- Place: `~/Applications` (Spotlight, Launchpad) plus a way to start it from the Desktop (symlink or a second copy; pick the one whose icon shows).
- Running the installer again replaces the bundle, and removes the `.command` files it made before (only the exact names from `TITLES`).
- The `.app` is made on the player's Mac, so no quarantine warning is expected; not checked.
- Update the macOS launcher entry in the platform-support concept, and "Open for the user" in [mac-launcher-cocoa-defaults](/tasks/mac-launcher-cocoa-defaults.md): its steps should name the `.app`.

## Done when
- `shortcut.py --selftest` (any OS) checks the bundle's files, the plist read back, the script with paths holding spaces, the .icns opened again, the no-icon case, and that an old `.command` is removed.
- The questions for the Mac are in mac-launcher-cocoa-defaults: does each `.app` open its own game at the start menu, with no Terminal and no GemRB launcher window; does it show the Dark Sun icon in Finder and on the Desktop; is there a security warning; which icon does the Dock show while the game runs (GemRB's is expected, since the script hands over to GemRB's own app).
