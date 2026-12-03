---
type: task
title: 'Installer: accept the Steam "Dark Sun Series" folder layout'
description: 'Let install.py and the DS2 CD-image step find the game data in the Steam layout (GAME\DARKSUN, GAME\RAVAGER, game.bin) as well as the GOG one.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tools/install.py, tools/cdimage_intr.py, tools/gamedirs.py, tools/ds2music.py, .okf/reference/reference-games.md]
tags: [installer, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Installer: accept the Steam "Dark Sun Series" folder layout

## Goal
A Steam owner can point the installer at the Steam game folder and get the same result as a GOG owner.

Result (2026-12-02): new `tools/gamedirs.py` finds the data folder (GOG folder, Steam `GAME\DARKSUN`/`GAME\RAVAGER` below the game folder or the series root), DS2's CD image (`game.gog`/`game.bin`) and `MUSIC\TrackNN.ogg` case-insensitively beside the data or two levels up. `install.py` resolves `--source`/`--ds2` with it and prints `--source: using <dir>`; `cdimage_intr.py` takes a folder as well as an image; `ds2music.py` finds Steam's `MUSIC\TRACK02.OGG`. Checked: `gamedirs.py ds1|ds2 <dir>` on the Steam root, game folders, `GAME\RAVAGER` and both GOG folders; `verify_source` says "known release" for the Steam root and `Dark Sun-ENG`; `cdimage_intr.py <Steam root>` writes all 43 lines; `ds2music.write` on Steam builds 21 playlists; `ds2music.py --selftest` ok. No harness scenario: none of these modules is on the build path (the installer run needs the user's install, not the harness), and no build file changed.

## Context
- Found by steam-vs-gog-releases; see "Steam release" in [Reference games](/reference/reference-games.md). The game data is byte-identical to GOG for DS1 English and DS2; only the layout and names differ.
- DS1: the data sits in `games\Dark Sun-ENG\GAME\DARKSUN\`. `install.py --source "…\Dark Sun-ENG"` fails with "DSUN.EXE missing"; `--source "…\GAME\DARKSUN"` passes as "known release".
- DS2: data in `games\Dark Sun 2\GAME\RAVAGER\`; the CD image is `game.bin` + `game.cue` beside `GAME\` (GOG: `game.gog` + `game.ins` in the game folder). Same bytes. `tools/cdimage_intr.py` already works on `game.bin` when given the path.
- CD audio: Steam `MUSIC\TRACK02.OGG` (upper case), GOG `MUSIC\Track02.ogg`. Any lookup must be case-insensitive (matters off Windows).

## Approach
- In `verify_source`, if `DSUN.EXE` is not in `--source`, try `GAME\DARKSUN` (DS1) / `GAME\RAVAGER` (DS2) below it, and the Steam series root + `games\Dark Sun-ENG\...`; print which folder was used.
- Where the DS2 CD image is looked up (INTR extraction, music), accept `game.gog` or `game.bin`, in the data folder or two levels up.
- Test with both installs (paths in the reference doc).

## Done when
- `install.py --source` accepts the Steam `Dark Sun-ENG` folder (and the series root), and the DS2 CD-image lookup finds `game.bin`.
