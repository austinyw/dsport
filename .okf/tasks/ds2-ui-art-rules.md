---
type: task
title: 'DS2 build: DS2 UI art and rule tables in DS2 Stage A'
description: 'build_ds2.extract takes the message, store and start-menu art from DS1 (DS2 has no BMP 3007 or CINE.GFF) and writes no rule tables, cinematics or sounds. Find the DS2 sources and read them.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/ds2-build-stage-b.md]
touches: [tools/build_ds2.py, tools/rules.py, tools/startui.py, tools/dialogui.py, tools/storeui.py, tools/music.py, tools/build_game.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: DS2 UI art and rule tables in DS2 Stage A

**Result (2026-12-03):** done. `build_ds2.py ab` reads all UI art from DS2_DATA (portraits aside), writes 177 DS2 sounds (D2S<nnn>.WAV) and the 55 rule tables from DS2's own files (DS2 rebuilt and rechecked after the rules change; DS1 `harness.py --all` 114/114); the DS2 start menu shows DS2's title card and stone buttons with no errors after `Loading Script Start`. DS1 output unchanged.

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

## Notes
- DS2 UI art (a contact sheet of every RESOURCE.GFF BMP below 20000): the 320x58 stone panel is BMP 12003 rows 0-57 (DS1: BMP 3007 rows 142-199), the 98x32 stone button BMP 19003 (= DS1 5016), the title card BMP 11011 with PAL 11011, stored upside down ("DARK SUN / WAKE OF THE RAVAGER"). 13001, 13007 and 10001 exist in both. `dialogui.PANELS`/`BUTTONS` pick the first id the game has; `startui.art` sees DS2 by the missing CINE.GFF.
- DS2 has no menu lettering ICONs (DS1 ICON 2048-2051) and its EXE has no start-menu strings: the four entries are written in DS2's FONT 100 in DS orange at 2x (`startui._font_text`).
- Sounds: `music.sound_effects(game, bino, prefix)` split out of `build_audio`; DS2 uses prefix `D2S` (the translator still plays `D1S`: noted in ds2-build-translator).
- Rules: DS2's DSUN.EXE has no copy of DS1's grid, but RESOURCE.GFF DATA 1001 is the same 576 bytes; the STR tables sit at DS1's offsets + 0x4710. `rules.read_grid`/`str_tables` take a DS2 EXE (OBJEX.GFF beside it); its 55 tables equal DS1's. DS2's level cap 15 is not applied: ds2-level-cap.
- Not done here: DS2 intro stills/credits (ds2-intro-cinematic); music stays with ds2-music-area-wiring.
- Checked: hidden GemRB on `build/darksun-ds2.cfg` reaches the start menu with no errors (screenshot: title + 4 buttons). `darksun-ds2-test.cfg` goes on to SetupGame and fails on `dspregen.2da` (no DS2 pregens: ds2-start-new-game's, as before). DS1 dialogui/storeui/startui output byte-identical to main's Stage A (18 files).
