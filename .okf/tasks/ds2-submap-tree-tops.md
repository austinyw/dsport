---
type: task
title: 'DS2 D2RG01 tree-top views as sub-maps'
description: 'GPL 30 climbs four trees in D2RG01 with borders x..x2 by y 0..14 set across two routines; the table resolves only the last by accident, so 20131-20133 have no sub-area.'
status: draft
task_state: in-progress
priority: 7
size: S
parent: ds2-submap-picture-gaps
touches: [tools/translate/submaps.py]
tags: [ds2, areas, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 D2RG01 tree-top views as sub-maps

**Opened (agent, 2026-12-10)** from [ds2-submap-picture-gaps](/tasks/ds2-submap-picture-gaps.md).

GPL 30's tree handlers (0x10, 0x3d, 0x6a, 0x97) each set `lnum[0..4]` (teleport x,y; border x1 = `lnum[2]`, x2 = `lnum[3]`; picture `lnum[4]` = 6, 7, 8, 9) and `CALL_LOCAL 181`, which after ASK_YES_NO sets `lnum[5]=0, lnum[6]=14` and calls the border routine (GPL 30@0x0168). `ChunkScan.merged` only merges runs of the same routine, last value wins, so the scan finds the 96..127 tree (bmp 9, 96,0+32,15) and misses 24,0+22,15 (bmp 6, 20131 112x80), 44,0+27,15 (bmp 7, 20132 128x80) and 69,0+28,15 (bmp 8, 20133 144x80); their aspects fit.

## Do
- Merge a run with the unconditional runs of the routine its `CALL_LOCAL` enters (caller run first, callee runs over it), so each tree is its own case.
- Check the new rects against D2RG01's sub-maps (63,0+63,27 from GPL 38 overlaps two of them) and the sub-area count in `ds2_submap_areas`.

## Justification
The climbable tree tops are views the game shows with their own pictures; without them the party sees the ground map while on a tree.
