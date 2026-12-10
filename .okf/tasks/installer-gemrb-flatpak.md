---
type: task
title: 'Installer: run the game with a Flatpak GemRB (org.gemrb.gemrb)'
description: 'find() reports a Flatpak GemRB as unusable; write a cfg with its /app paths and launch it with flatpak run --filesystem for the game folder.'
status: draft
task_state: proposed
parent: installer-gemrb-linux-detect
priority: 8
size: M
depends_on: []
touches: [tools/gemrb_fetch.py, tools/install.py, tools/build_game.py]
tags: [installer, gemrb, linux]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T08:00:00Z
---

# Installer: use a Flatpak GemRB

**From installer-gemrb-linux-detect (2026-12-10):** Flathub's `org.gemrb.gemrb` (manifest `flathub/org.gemrb.GemRB`, GemRB v0.9.5) has no `--filesystem` permission, and inside the sandbox its files are `/app/bin/gemrb`, `/app/lib/gemrb/plugins`, `/app/share/gemrb`. Its wrapper `org.gemrb.gemrb.sh` runs `gemrb $@` with a cfg from `$XDG_CONFIG_HOME/gemrb`. `gemrb_fetch.find()` now lists it as "not used".

**Justification:** Flatpak is the usual install path on immutable distributions (Steam Deck, Silverblue), where the AppImage route may be the only other option. Only worth doing if players ask; the AppImage already covers Linux.

## Do
- Write the cfg with the sandbox paths (`GemRBPath=/app/share/gemrb`, `PluginsPath=/app/lib/gemrb/plugins`) when the GemRB is a Flatpak, and print `flatpak run --filesystem=<out> --command=gemrb org.gemrb.gemrb -c <out>/darksun-ds1.cfg` as the launch command.
- Check on a real Flatpak install that the game, saves and cache paths work inside the sandbox.
