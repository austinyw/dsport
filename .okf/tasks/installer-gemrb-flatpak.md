---
type: task
title: 'Installer: run the game with a Flatpak GemRB (org.gemrb.gemrb)'
description: 'find() reports a Flatpak GemRB as unusable; write a cfg with its /app paths and launch it with flatpak run --filesystem for the game folder.'
status: draft
task_state: needs-user
parent: installer-gemrb-linux-detect
priority: 8
size: M
depends_on: []
touches: [tools/gemrb_fetch.py, tools/install.py, tools/build_game.py]
tags: [installer, gemrb, linux]
verify_none: installer and cfg paths only, unchanged unless the GemRB is a Flatpak; covered by gemrb_fetch.py --selftest (fake Flatpak deployment)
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

## Done (2026-12-12)
- `paths.flatpak_app(root)`: the app-id when root is a Flatpak deployment's `files/` (read from the `metadata` beside it); `paths.sandbox_path` maps a host path under it to `/app/...`; `paths.GEMRB_FLATPAK`, `GEMRB_CFG_DATA`, `GEMRB_CFG_PLUGINS`.
- `build_game.write_cfgs` writes `GemRBPath` / `PluginsPath` from the `GEMRB_CFG_*` values (same as before for any non-Flatpak GemRB).
- `gemrb_fetch.find()` now checks an installed Flatpak (after AppImages) like any other GemRB (version, demo data) instead of listing it as "not used".
- `install.py` prints `flatpak run --filesystem=<dir>... --command=gemrb <app-id> -c <cfg>` (`flatpak_shares(lay)`: game, GUIScripts, cache, saves, cfg folder, nested ones dropped), skips the `ldd` host-library check for a Flatpak, and makes no shortcut for one yet (follow-up `installer-gemrb-flatpak-shortcut`).
- Checked: `gemrb_fetch.py --selftest` (new fake Flatpak deployment: layout, app-id, `/app` mapping, `_check`, shares, launch command) passes on Windows and in WSL; in WSL a fake deployment as `DS_GEMRB` gives `paths.GEMRB_CFG_DATA=/app/share/gemrb`, `GEMRB_CFG_PLUGINS=/app/lib/gemrb/plugins`.

## Open questions (needs-user)
The "Check on a real Flatpak install" step cannot be done here: WSL Ubuntu has no `flatpak` and `sudo` needs a password (`sudo -n true`: "interactive authentication is required"). On a Linux machine with Flatpak (or WSL after `sudo apt install flatpak`):
1. `flatpak install --user flathub org.gemrb.gemrb`, then `python3 tools/install.py ds1 --source <DS1 folder>` (no `--gemrb`): it should print `gemrb: found GemRB 0.9.5 in ~/.local/share/flatpak/app/org.gemrb.gemrb/current/active/files` and end with the `flatpak run ...` line.
2. Run that line: does the title menu come up, and do a save and reload work (saves under the out folder, cache filled)?
3. Unknowns to report back: whether the Flathub build installs `share/gemrb/demo` and `GUIScripts/demo` (if not, `find()` reports it "lacks demo"), whether its core library sits under `lib/gemrb` or elsewhere (if `version_of` misses it, find reports "unknown version"), and whether the GemRB inside the sandbox runs our copied GUIScripts with its own Python.
**Note (agent, 2026-12-19):** since the user raised MIN_GEMRB to 0.9.6 (2026-12-12), `install.py` refuses a Flathub GemRB 0.9.5 like any 0.9.5 release, so step 1 above cannot pass until Flathub carries 0.9.6. The Linux steps for the user are in `work/linux-checks/3-flatpak.txt` (step 0 reads the Flathub version first).
