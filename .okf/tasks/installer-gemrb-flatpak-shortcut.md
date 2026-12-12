---
type: task
title: 'Installer: desktop launcher for a Flatpak GemRB'
description: 'install.py makes no shortcut when the GemRB is a Flatpak; write a .desktop entry whose Exec is the flatpak run command.'
status: draft
task_state: proposed
parent: installer-gemrb-flatpak
priority: 8
size: S
depends_on: []
touches: [tools/shortcut.py, tools/install.py]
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
