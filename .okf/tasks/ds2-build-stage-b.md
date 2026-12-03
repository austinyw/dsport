---
type: task
title: 'DS2 build: Stage B into build/ds2 and DS2 cfgs'
description: 'Compile work/ds2/src into a DS2 game folder (OUT/ds2) with its own launch cfgs, by parametrising build_game.compile_game by game instead of copying it.'
status: draft
task_state: open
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
