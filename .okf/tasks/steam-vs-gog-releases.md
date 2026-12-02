---
type: task
title: 'Do the Steam and GOG releases of DS1 and DS2 differ?'
description: 'Compare the Steam "Dark Sun Series" install with the GOG installs the port is built from, file by file, and record whether the installer has to handle both.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [.okf/reference/reference-games.md]
tags: [research, ds1, ds2, installer]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T12:00:00Z
---

# Do the Steam and GOG releases of DS1 and DS2 differ?

## Goal
Know whether the Steam release of the two games has the same game data as the GOG release the port is developed against, and what the installer needs if it does not.

Result (2026-12-01): DS1 English and DS2 game data are byte-identical to GOG; only the folder layout and the CD image name (`game.bin`/`game.cue` vs `game.gog`/`game.ins`) differ. The German DS1 is a localized build (text, font, icons, shorter cinematics). Details in [Reference games](/reference/reference-games.md); follow-ups: installer-steam-layout, ds1-german-version.

## Context
- Asked by the user, 2026-12-01.
- Steam install: `C:\Steam\steamapps\common\Dungeons & Dragons Dark Sun Series`. It holds `games\Dark Sun-ENG`, `games\Dark Sun-GER`, `games\Dark Sun 2` and a Qt `Launcher\` (`launcher-confs`, `contents.json`, `Version.txt`).
- GOG installs: `D:\Downloads\gemrb\games\Dark Sun` (DS1, floppy version) and `D:\Downloads\gemrb\games\Dark Sun 2` (DS2, CD version); see [Reference games](/reference/reference-games.md).
- Steam ships a German DS1 (`Dark Sun-GER`), which the GOG install does not have here.

## Approach
- Compare each pair of folders by relative path, size and hash (a small script with compact output; do not read the files). Report files only on one side and files that differ.
- For files that differ, say what kind they are: game data (`*.GFF`, `*.DAT`, the executables), DOSBox configuration, or store wrapper files.
- DS1: is Steam's English version the same floppy version as GOG's (same executable, same `GFF` set)? DS2: does Steam carry the CD image and the CD audio like GOG (`game.gog`, `MUSIC\TrackNN.ogg`) or under other names, and are the `INTRn.VOC` lines present?
- Note what `Dark Sun-GER` changes against `Dark Sun-ENG` (text resources only, or also pictures and speech).
- Run `install.py`'s install verification against the Steam folders (read only) and note what it says.

## Done when
- [Reference games](/reference/reference-games.md) lists the Steam install and states, per game, whether it is identical to GOG or how it differs.
- Each difference that affects the port (installer input detection, the CD image name, a German version) is filed as its own task.
