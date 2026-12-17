---
type: task
title: 'Installer: Dark Sun icon on the macOS .command launcher'
description: 'Give the .command files on the macOS desktop the game icon as a custom Finder icon; they show the plain script icon.'
status: draft
task_state: proposed
parent: installer-shortcut-icon
priority: 8
size: S
depends_on: []
verify_none: 'macOS launcher only, no game behaviour; checked by shortcut.py --selftest and on a Mac'
touches: [tools/shortcut.py]
tags: [installer, macos]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T21:00:00Z
---

# Installer: Dark Sun icon on the macOS .command launcher

**From installer-shortcut-icon (2026-12-17):** Windows and Linux launchers now show each game's own icon; a `.command` file has no icon field, so on macOS `shortcut.copy_icon` returns None and DS1 and DS2 look the same.
**Justification:** the same request as on Windows (the user asked for Dark Sun icons on the shortcuts); needs a Mac to check, so it was not guessed at.

## Do
- In `shortcut.make` on macOS, write the 256 px PNG (`ico_png`) beside the cfg and set it as the `.command`'s custom icon. Idea, untested: `osascript -l JavaScript` calling `NSWorkspace.sharedWorkspace.setIconForFileOptions` with an `NSImage` of the PNG. A failure must only warn.

## Done when
- On a real Mac, Finder shows the two icons on the desktop after the installer ran, and the `.command` files still start the games.
