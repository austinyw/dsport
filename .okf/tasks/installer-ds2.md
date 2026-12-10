---
type: task
title: 'Installer: convert DS2 as a playable game, not only as a portrait source'
description: 'install.py takes a DS2 install and runs the DS2 build (build_ds2.py Stage A + compile_game(paths.DS2)) from the player''s own copy, verified by hash like DS1; later it writes the combined one-folder game of game-select-one-install.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/build_ds2.py, tools/paths.py]
tags: [installer, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T15:00:00Z
---

# Installer: convert DS2 as a playable game

**Opened (user, 2026-12-10)**, from the install plan ("what about the entire ds2 game?").

## Now
The DS2 port builds and plays (`build_ds2.py ab`, suite `harness.py --all --ds2` 33/33 on main, 2026-12-09), but only through the developer path: `build_ds2.py` reads the dev checkout's extract and `paths`. The player installer `tools/install.py` knows only DS1 (`KNOWN` has DS1's hashes, `--game` choices `ds1`); its `--ds2` option only offers DS2's portraits to the DS1 game.

## Do
- `install.py --game ds2 --source <DS2 dir>` (GOG or Steam layout, `gamedirs.data_dir`) runs every step `build_ds2.py ab` needs, from the player's copy alone: the extract steps the dev build relies on (records, CD image step), Stage A, Stage B into `--out`, the DS2 cfg.
- `KNOWN['ds2']`: SHA-256 of the DS2 files the converter reads (GOG release the port is built on; Steam differences per [steam-vs-gog-releases](/tasks/steam-vs-gog-releases.md)).
- `--game both` once [game-select-one-install](/tasks/game-select-one-install.md) lands: one run builds the combined folder.
- A clean-machine check: a fresh work/out folder and no dev extract, then a DS2 scenario on the result.

## Done when
`install.py --game ds2` on a clean work/out folder gives a DS2 game that passes `harness.py --ds2` smoke scenarios.
