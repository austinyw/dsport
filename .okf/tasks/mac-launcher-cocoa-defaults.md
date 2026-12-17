---
type: task
title: 'macOS launcher: feed GemRB the game settings through its defaults, not -c'
description: 'GemRB on macOS (Cocoa wrapper, every version) ignores argv, so the .command launcher must import the game settings into the org.gemrb.gemrb defaults and open the app on the game folder; also fix the "zsh: no such file or directory" the .command gives.'
status: draft
task_state: needs-user
parent: installer-launchers-real-check
priority: 2
size: M
depends_on: [/tasks/mac-gemrb-ship-build.md, /tasks/mac-launcher-app-bundle.md]
touches: [tools/shortcut.py, tools/install.py, .okf/project/platform-support.md]
tags: [installer, macos]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T20:00:00Z
---

# macOS launcher: game settings through GemRB's defaults

**From the user's launcher check (2026-12-12, macOS 15.6.1 arm64):** install finished (`gemrb-build\launcher-check\mac_install.log`: both games built, `shortcut: ~/Desktop/Dark Sun - Shattered Lands (GemRB).command`). Double-clicking the `.command` gives `zsh: no such file or directory`. Running its `exec` line by hand opens GemRB's Cocoa launcher window (game type "auto", Launch button); the log shows GemRB looking in `Contents/Resources/demo`, i.e. our `-c <cfg>` was not used.

**Why (read in ship `platforms/apple/CocoaWrapper/mac/CocoaWrapper.mm`):** on macOS the `gemrb` executable is always the Cocoa wrapper (`gemrb/CMakeLists.txt` `IF(APPLE)` builds `CocoaWrapper.mm` into the bundle), and its `main(argc, argv)` ignores argv. `launchGame` builds the config from `defaults.plist` plus the user's `org.gemrb.gemrb` defaults domain, flattening nested dictionaries over the root keys (so a `SavePath` must go inside `AdditionalPaths`, which `applicationWillFinishLaunching` fills with `SavePath = GamePath` when absent). `application:openFile:` given a folder sets `GamePath` and launches at once with no config window. So `-c` never works on macOS, with 0.9.5 or master.

## Do
- The `zsh` error: the file itself is sound (user, 2026-12-12: `od -c` shows `#!/bin/sh\n`, LF line ends, `cd '<.../Contents/MacOS>' || exit 1`, `exec '<...>'`; 266 bytes, `-rwxr-xr-x`, xattrs only `com.apple.lastuseddate#PS`, `com.apple.macl`, `com.apple.provenance`, no quarantine). So the shebang is not it; the full error line (which path zsh names) is still unknown. Reproduce after the rewrite; if it remains, ask for that line and the Terminal window text.
- `.command` (shortcut.command_script for darwin): write the game's settings (the cfg's keys, `SavePath`/paths inside `AdditionalPaths` as the wrapper expects, `TerminateOnClose=1`) as a plist beside the cfg at install time; the script runs `defaults import org.gemrb.gemrb <plist>` (DS1 and DS2 share the domain, so every launch re-imports its own) and then opens the app on the game folder (`open -a <GemRB.app> <GamePath>`, or the binary with the folder as its only argument), so the wrapper skips its window.
- Prefer a GemRB-side way if master has one by then (check upstream for a `-c` / argv change to the Cocoa wrapper); an upstream issue only if the port needs it (upstream-port-scope-only).
- Selftest: the plist text and the script for a path with spaces.

## Done when
Selftest passes; the user double-clicks each `.command` on the Mac and the game opens at its start menu (needs a working macOS GemRB: [mac-gemrb-ship-build](/tasks/mac-gemrb-ship-build.md)).

## Result (2026-12-17): written, waiting for the Mac
- Upstream master (5a9dff654) has no `-c` / argv support in the Cocoa wrapper (its code is as in 0.9.5), so the launcher does it: `shortcut.write_mac_plist` writes `<cfg name>.plist` beside the cfg, the `.command` runs `/usr/bin/defaults import org.gemrb.gemrb <plist>` and then `<gemrb binary> <GamePath>`. `open -a` was not used: the installer's bundle folder is `gemrb/0.9.5`, without `.app`. `install.py` prints the same commands on macOS.
- Checked on Windows: `shortcut.py --selftest` passes (plist text and script, paths with spaces). Throwaway check: the `.command` made from main's real `build/darksun-ds1.cfg`, in a folder `a b (c)`, run by `sh` with stub `defaults` and `gemrb`: exit 0, `defaults` got 3 arguments and `gemrb` got the one folder. Merging the plist over 0.9.5's `defaults.plist` the way the wrapper does gives all 14 cfg settings unchanged.
- Not checked: anything on a real Mac. The cause of the `zsh: no such file or directory` was not found, and nothing here is known to fix it.

## Open for the user
**Wait for [mac-launcher-app-bundle](/tasks/mac-launcher-app-bundle.md)** (user, 2026-12-17): it replaces the `.command` files with `.app` launchers and rewrites these steps.

Needs a GemRB that starts on the Mac ([mac-gemrb-ship-build](/tasks/mac-gemrb-ship-build.md)) and an install made with this change (run the installer again on the Mac).
1. Double-click `Dark Sun - Shattered Lands (GemRB).command`, then the DS2 one, then DS1 again: does each open its own game at the start menu, with no GemRB launcher window to click through?
2. If `zsh: no such file or directory` is still there: the full line (which path it names) and the rest of the Terminal window's text.
