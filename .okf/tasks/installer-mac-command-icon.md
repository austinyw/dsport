---
type: task
title: 'Installer: Dark Sun icon on the macOS .command launcher'
description: 'Give the .command files on the macOS desktop the game icon as a custom Finder icon; they show the plain script icon.'
status: draft
task_state: rejected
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

User decision (2026-12-18) — Reject the .command icon task. The .app bundle supersedes it.

## Open for the user (2026-12-17)
**Recommendation: reject this task as superseded by [mac-launcher-app-bundle](/tasks/mac-launcher-app-bundle.md).** That open task records your decision of 2026-12-17 to replace the `.command` launcher with an `.app` "before the Mac retest, so the launcher is checked once", and the `.app` carries the icon itself (`CFBundleIconFile`, an `.icns` in `Contents/Resources`). An icon on the `.command` would be deleted with the `.command` and would add one more untested step to the Mac check. Set `task_state: rejected` if you agree; promote it again only if the `.app` route is dropped.

What was tried (worker, 2026-12-17; reverted, not committed, so the `.app` work starts from clean code):
- `copy_icon` on darwin wrote the PNG beside the cfg, as on Linux (the `.app` task can reuse that path: Pillow converts a PNG to `.icns`).
- `set_mac_icon(png, path)` ran `/usr/bin/osascript -l JavaScript -e <script> <png> <path>`, the script being `ObjC.import('AppKit'); function run(argv) { var image = $.NSImage.alloc.initWithContentsOfFile(argv[0]); if (image.isNil()) throw new Error('cannot read ' + argv[0]); if (!$.NSWorkspace.sharedWorkspace.setIconForFileOptions(image, argv[1], 0)) throw new Error('setIcon refused'); }`, called from `make` after each `.command` is written; `CalledProcessError`, `OSError` and a 60 s timeout only warned. `shortcut.py --selftest` passed on Windows with a stub `run`; never run on a Mac. Fallback if the `.app`'s Desktop link shows no icon: this call gives any file or folder a custom Finder icon.
- Unchecked, for any Mac icon: `gamedirs.icon` finds only the Windows stores' `.ico` (`goggame-<id>.ico`, `game.ico`) in the game data folder; a Mac GOG install may hold an `.icns` instead.
