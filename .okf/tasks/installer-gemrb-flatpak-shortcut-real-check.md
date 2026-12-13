---
type: task
title: 'Installer: check the Flatpak GemRB launcher on a real Flatpak'
description: 'Start the game from the .desktop launcher install.py --shortcut writes for a Flatpak GemRB, on a Linux box with Flatpak.'
status: draft
task_state: open
parent: installer-gemrb-flatpak-shortcut
priority: 8
size: S
depends_on: [/tasks/installer-gemrb-flatpak.md]
touches: []
tags: [installer, gemrb, linux]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Installer: check the Flatpak GemRB launcher on a real Flatpak

**From installer-gemrb-flatpak-shortcut (2026-12-12):** `shortcut.make` now writes `Exec=flatpak run --filesystem=<dir>... --command=gemrb org.gemrb.gemrb -c <cfg>` with `Path=<cfg's folder>`; checked only as text (selftest on Windows and WSL), since WSL has no `flatpak` and `sudo` needs a password.
**Justification:** a quoting slip or a sandbox that does not keep `Path=` as its current folder would only show on a real Flatpak; Steam Deck / Silverblue players start games from the menu.

## Do
- Once [installer-gemrb-flatpak](/tasks/installer-gemrb-flatpak.md)'s real-install check is answered, on the same machine run `install.py --shortcut` with the Flatpak GemRB, start the game from the menu entry, and confirm it reaches the main menu with saves and cache in the install folder (and that 0.9.5's cwd-relative `Shaders/` lookup, pitfalls.md, finds the sandbox's own copy).
