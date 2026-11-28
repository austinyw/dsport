---
type: task
title: 'Install/build: game file names in any case; CaseSensitive=1 in the cfg'
description: 'The converter opens GPLDATA.GFF, RESOURCE.GFF, SEGOBJEX.GFF, RGN*.GFF, DSUN.EXE by upper-case name, which fails on Linux for a lower-case copy; and GemRB needs CaseSensitive=1 to find our mixed-case output there.'
status: draft
task_state: open
priority: 7
size: S
depends_on: [/tasks/mac-linux-support.md]
touches: [tools/gff.py, tools/dump_records.py, tools/dump_assets.py, tools/region.py, tools/portraits.py, tools/rules.py, tools/build_game.py]
tags: [platform, install]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T18:00:00Z
---

# Install/build: game file names in any case; CaseSensitive=1 in the cfg

## Goal
A Dark Sun folder whose files are lower case converts on a case-sensitive file system, and the built game loads there.

## Context
- Audit item 2 in [platform-support](/project/platform-support.md). `install.py` already has a case-insensitive `find()`; nothing else uses it.
- Call sites: `dump_records.py:10-12`, `dump_assets.py:19-26`, `region.py:24-26`, `portraits.py:33-63`, `rules.py:506`, `build_game.py:208`.
- GemRB.cfg.sample: "If your installed game files are residing on a case sensitive filesystem then you need to set this value to 1, it has no effect on Windows."

## Approach
1. One helper (e.g. `gff.game_file(root, name)`) that resolves a name case-insensitively; use it at every call site.
2. `write_cfgs()` writes `CaseSensitive=1`.

## Done when
A build from a lower-cased copy of the DS1 folder equals the normal build, and the full scenario suite still passes. (A true case-sensitive test needs Linux or `fsutil file setCaseSensitiveInfo`, which needs admin.)
