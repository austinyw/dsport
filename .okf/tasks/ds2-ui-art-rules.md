---
type: task
title: 'DS2 build: DS2 UI art and rule tables in DS2 Stage A'
description: 'build_ds2.extract takes the message, store and start-menu art from DS1 (DS2 has no BMP 3007 or CINE.GFF) and writes no rule tables, cinematics or sounds. Find the DS2 sources and read them.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/ds2-build-stage-b.md]
touches: [tools/build_ds2.py, tools/rules.py, tools/startui.py, tools/dialogui.py, tools/storeui.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: DS2 UI art and rule tables in DS2 Stage A

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-b](/tasks/ds2-build-stage-b.md). Stage B is shared (`build_game.compile_game(paths.DS2)`). `build_ds2.extract` now runs the DS1 Stage A UI writers, tried on DS2_DATA on 2026-12-03:

- work on DS2_DATA: `fonts.main` (RESOURCE.GFF FONT 100), `loadui.main`, `portraits.main` (both sets, as DS1), `mapflags.main` (no game data);
- fail on DS2_DATA, so they read DS1_DATA for now (the DS2 build needs the DS1 install): `dialogui.main` and `storeui.art` (KeyError: DS2 RESOURCE.GFF has no BMP 3007, the stone panel), `startui.art` (DS2 has no CINE.GFF);
- not run: `cinematics.main` (DS1 cinematics), `music.build_audio` (DS2 music has its own tasks: ds2-music-area-wiring, music-ds2-cd-tracks; DS2 sounds have none), `rules.write(bino, strref, DSUN.EXE)` (race/class/ability tables). Stage B skips the DS1 pregens for DS2 for want of these tables; a DS2 party is [ds2-start-new-game](/tasks/ds2-start-new-game.md)'s.

## Do
- Find DS2's message/store panel art and title screen (another BMP id in RESOURCE.GFF, or another GFF) and read them from DS2_DATA, so the DS2 build needs no DS1 install for UI art.
- DS2 sounds through `music.build_audio`'s sound part (or a split of it).
- Rule tables from the DS2 EXE (a DS1 party imports into DS2, so they likely match DS1's), or the DS1 ones with a note why.

## Done when
`build_ds2.py ab` reads UI art from DS2_DATA only (portraits aside), writes the rule tables and DS2 sounds, and the DS2 start menu still loads with no errors.
