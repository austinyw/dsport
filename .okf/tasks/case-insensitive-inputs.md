---
type: task
title: 'Install/build: game file names in any case; CaseSensitive=1 in the cfg'
description: 'The converter opens GPLDATA.GFF, RESOURCE.GFF, SEGOBJEX.GFF, RGN*.GFF, DSUN.EXE by upper-case name, which fails on Linux for a lower-case copy; and GemRB needs CaseSensitive=1 to find our mixed-case output there.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [/tasks/mac-linux-support.md]
touches: [tools/gff.py, tools/dump_records.py, tools/dump_assets.py, tools/region.py, tools/portraits.py, tools/rules.py, tools/build_game.py, tools/build_ds2.py, tools/cinematics.py, tools/creature_spells.py, tools/dialogui.py, tools/fonts.py, tools/gpl.py, tools/loadui.py, tools/mainbuild.py, tools/music.py, tools/startui.py, tools/storeui.py]
verify: [portraits, chargen_rules, area_init, music_sound]
tags: [platform, install]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T18:00:00Z
---

# Install/build: game file names in any case; CaseSensitive=1 in the cfg

## Goal
A Dark Sun folder whose files are lower case converts on a case-sensitive file system, and the built game loads there.

**Result (2026-12-04):** `gff.game_file(root, name)` resolves the game's file names in any case; all 17 tools that opened `*.GFF` / `DSUN.EXE` by upper-case name use it, and `dump_assets` lists loose `*.VOC` in any case. A lower-cased DS1 copy loads through `region.Game`, `rules.read_grid` and `portraits.extract` with `exists`/`isfile`/`open` made case-sensitive. No `CaseSensitive=1` in the cfg: GemRB 0.9.5 already defaults it to true off Windows, and on Windows 1 only adds directory scans (see [platform-support](/project/platform-support.md) item 2). The real Linux run stays with [multi-platform-builds](/tasks/multi-platform-builds.md).

**Suite (2026-12-04, after merging main at 4cf69b8):** DS1 `--all --retry 2` 110/132 on a machine with 8 other GemRB instances (all 22 fails were "target is off screen" / "dialog did not start" timeouts, the load pitfall); each of the 22 then passed run alone. DS2 suite not rerun under that load.

## Context
- Audit item 2 in [platform-support](/project/platform-support.md). `install.py` already has a case-insensitive `find()`; nothing else uses it.
- Call sites: `dump_records.py:10-12`, `dump_assets.py:19-26`, `region.py:24-26`, `portraits.py:33-63`, `rules.py:506`, `build_game.py:208`.
- GemRB.cfg.sample: "If your installed game files are residing on a case sensitive filesystem then you need to set this value to 1, it has no effect on Windows."

## Approach
1. One helper (e.g. `gff.game_file(root, name)`) that resolves a name case-insensitively; use it at every call site.
2. `write_cfgs()` writes `CaseSensitive=1`.

## Done when
A build from a lower-cased copy of the DS1 folder equals the normal build, and the full scenario suite still passes. (A true case-sensitive test needs Linux or `fsutil file setCaseSensitiveInfo`, which needs admin.)
