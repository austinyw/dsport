---
type: task
title: 'BIFC packaging'
description: 'The deduped TIS compress from 468 MB to 30 MB; GemRB reads compressed BIFC archives listed in chitin.key.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/build-size.md]
touches: [tools/build_game.py, tools/ie/formats.py]
tags: [build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T15:00:00Z
---

# BIFC packaging

## Goal
Evaluate packing the area art (TIS/MOS/BMP) into BIFC V1.0 archives (one per area) listed in chitin.key instead of loose override files (the build writes an empty key now). GemRB decompresses a BIFC into its cache directory on first access (BIFImporter::DecompressBIFC), so check whether the disk saving holds at runtime (is the cache cleared at start?) and what it costs in area load time. Native engine feature, no GemRB change.

**Result (2026-11-27):** done, on by default (DS_BIFC=0 disables). Area art 577 MB -> 44 MB (32 .cbf in data/, chitin.key); runtime cache = areas visited this session (cleared at each start), worst area decompresses in 35 ms. 41/41 scenarios pass. Details: [IE binary formats](/conversion/ie-binary-formats.md).

## Context
- [IE binary formats](/conversion/ie-binary-formats.md), section "TIS tile dedupe" (sizes measured 2026-11-27).

## Done when
Build size, runtime cache size and area load time measured before and after; all scenarios pass.

## Depends on
- [Build size](/tasks/build-size.md)
