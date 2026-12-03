---
type: task
title: 'DS2 build: Stage B into build/ds2 and DS2 cfgs'
description: 'Compile work/ds2/src into a DS2 game folder (OUT/ds2) with its own launch cfgs, by parametrising build_game.compile_game by game instead of copying it.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/paths.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: Stage B into build/ds2 and DS2 cfgs

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-a](/tasks/ds2-build-stage-a.md). `tools/build_ds2.py` writes the DS2 area sources (19 areas, `D2RG<id>`) and `game.yaml` into `work/ds2/src`, the same layout as DS1's Stage A.

## Do
- Parametrise `compile_game`, `write_cfgs` and `deploy_guiscripts` (SRCDIR, MERGED, PATCHES, GAME, OVR, CFG, TEST_CFG, LOG) by game. DS2 gets `work/ds2/merged`, `patches/ds2/`, `OUT/ds2`, `OUT/darksun-ds2.cfg` and `-test.cfg`. Saves and cache must not collide with DS1 (a separate SavePath at least).
- Decide for each DS1-only step (pregens, DS1 spells, rule tables from DSUN.EXE, DS1 portraits/fonts/UI art) whether DS2 shares it, skips it, or needs its own version. Skipped steps become tasks.
- It must work with today's areas-only src: the game folder needs no actors to start.
- `build_ds2.py b` (or `ab`) runs it. The DS1 `build_game.py` output stays unchanged (compare the file lists and run a scenario).

## Done when
`build_ds2.py` produces `build/ds2` and `build/darksun-ds2.cfg`, and GemRB loads that cfg to the start menu with no errors in GemRB.log.

**Result (2026-12-03):** done. `build_ds2.py ab` builds build/ds2 and darksun-ds2[-test].cfg through `compile_game(paths.DS2)`; GemRB loads the DS2 cfg to the start menu with only the `randitem.2da` error DS1 also logs; DS1 output unchanged.

## Notes (agent, 2026-12-03)
- `paths.Layout` holds one game's Stage B paths; `paths.DS1` keeps the old names (GAME, OVR, LOG, CFG, TEST_CFG, CACHE, SAVES, GUI, work/ds1/src) and `paths.DS2` is work/ds2/{src,merged}, patches/ds2, OUT/ds2, OUT/darksun-ds2[-test].cfg, with its own OUT/cache-ds2, saves-ds2 and gui-ds2 (GUIScriptsPath), so nothing mixes with DS1.
- `build_game.compile_game(lay=paths.DS1)`, `merge_patches`, `pack_area_art`, `deploy_guiscripts` and `write_cfgs` take the layout. `build_ds2.py [a|b|ab] [regions]` runs Stage A and/or `compile_game(paths.DS2)`.
- DS1-only steps, per step: shared as is (demo assets, Stage A binaries, avatars and moverate rows, DSCOMBAT and the hand-written override files, the DS1 spell table `spells.write`, the anim check); skipped for DS2 (no `dlg/` or `baf/` yet: ds2-build-translator; the DS1 pregens, which need rule tables; the build stamp: ds2-build-stamp); Stage A UI art now in `build_ds2.extract` (font, load screens, portraits from DS2 data; message, store and start-menu art from DS1 data; rule tables, cinematics and sounds not yet: ds2-ui-art-rules).
- Without DSFONT GemRB aborts at startup (`Core/FATAL: Unable to load font resource: DSFONT`), and without dsstart/dsstbtn BAMs the start menu has no buttons: that is why the UI writers moved into DS2 Stage A here.
- Checked: `build_ds2.py ab` builds 19 areas, 206 actor types; `gemrb.exe -c build/darksun-ds2.cfg` reaches `Loading Script Start` with one error, `Couldn't find 'randitem.2da'`, which the DS1 build logs too (the demo has none; pre-existing).
- DS1 unchanged: `build_game.py ab` in this worktree gives the same build/ds1 file list as main's build except 12 `DSP*.PRO` (+ the GemRB.log), which come from spell-area-projectiles (0b953ad, committed after main's build); `darksun-ds1-test.cfg` has the same keys and paths; `harness.py arena_opening` PASS 24/24.
