---
type: task
title: 'Installer: desktop launcher for a Flatpak GemRB'
description: 'install.py makes no shortcut when the GemRB is a Flatpak; write a .desktop entry whose Exec is the flatpak run command.'
status: draft
task_state: done
parent: installer-gemrb-flatpak
priority: 8
size: S
depends_on: []
touches: [tools/shortcut.py, tools/install.py]
verify_none: installer tools only (shortcut.py, install.py), no build input, scenario or GemRB-run tool; checked by shortcut.py --selftest on Windows and WSL Linux
tags: [installer, gemrb, linux]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Installer: desktop launcher for a Flatpak GemRB

**From installer-gemrb-flatpak (2026-12-12):** with a Flatpak GemRB, `install.py` prints `flatpak run --filesystem=<dir>... --command=gemrb org.gemrb.gemrb -c <cfg>` but skips `--shortcut` ("not made for a Flatpak GemRB yet"), because `shortcut.make(game, binary, cfg)` builds `Exec=<binary> -c <cfg>` and `Path=<binary's folder>`, which for a Flatpak would run the host copy of `files/bin/gemrb` outside the sandbox.

**Justification:** players who install through Flatpak (Steam Deck, Silverblue) start games from the application menu, not a terminal; without a launcher they must keep the printed command.

## Do
- Let `shortcut.make` take the full argv (`install.launch_command`'s list) instead of binary + cfg, and write `Exec=` from it (each argument through `desktop_quote`), `Path=` the cfg's folder.
- Selftest the `.desktop` text for a Flatpak argv; check on a real Flatpak install once `installer-gemrb-flatpak`'s real-install check is answered.

## Result
**Result (2026-12-12):** `install.launch_argv(binary, cfg, flatpak, shares)` returns the argv that `launch_command` now only quotes; `shortcut.make(game, argv, dirs=None)` takes it, so `install.py --shortcut` makes launchers for a Flatpak GemRB too (the "not made for a Flatpak GemRB yet" branch is gone). `.desktop` `Exec=` is every argv entry through `desktop_quote`; the macOS `.command` is `shlex.join(argv)`; the Windows `.lnk` arguments are `list2cmdline(argv[1:])`. Start folder (`start_dir`): a GemRB binary's own folder as before (native Linux/macOS unchanged), the cfg's folder for a bare command (`flatpak`), which `flatpak_shares` always shares into the sandbox; Windows still starts in the cfg's folder. Evidence: `shortcut.py --selftest` ok on Windows (real `.lnk` read back through COM: target, `-c "<cfg>"`, cfg's folder) and in WSL Ubuntu (`python3`), whose run also wrote a real `.desktop` through `make()` for a Flatpak argv: `Exec=flatpak run "--filesystem=/home/p/Dark Sun" --command=gemrb org.gemrb.gemrb -c "/home/p/Dark Sun/darksun-ds1.cfg"`, `Path=/home/p/Dark Sun`. `gemrb_fetch.py --selftest` (uses `launch_command`) ok on both. Not done: a check on a real Flatpak install, which waits on [installer-gemrb-flatpak](/tasks/installer-gemrb-flatpak.md)'s needs-user answer (WSL has no `flatpak`); filed as [installer-gemrb-flatpak-shortcut-real-check](/tasks/installer-gemrb-flatpak-shortcut-real-check.md).
