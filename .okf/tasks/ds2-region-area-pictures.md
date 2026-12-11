---
type: task
title: 'DS2 region areas get their init picture'
description: 'MAS 61 (D2RG3D, 21625/21626 by gflag[442]) and D2RG32 (21350) show a picture for the whole region; only sub-areas get one now.'
status: draft
task_state: proposed
priority: 7
size: S
parent: ds2-submap-picture-gaps
touches: [tools/build_ds2.py]
tags: [ds2, areas, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 region areas get their init picture

**Opened (agent, 2026-12-10)** from [ds2-submap-picture-gaps](/tasks/ds2-submap-picture-gaps.md).

`build_ds2.submap_picture` only gives sub-areas a picture. MAS 61's init shows bmp 0 (21625) or bmp 1 (21626) by `gflag[442]` with no border, so it is the picture of D2RG3D outside its one sub-map (0,0+45,98); D2RG32's one whole-region border shows 21350. The region area keeps the map drawn from its tiles.

## Do
- After [ds2-submap-region-remainder](/tasks/ds2-submap-region-remainder.md) settles what the region area covers, give it the init's picture (the flag's start value picks which), with the same canvas as `submap_picture`.
- Decide whether the flag's other picture needs a runtime swap (GemRB has no per-area MOS switch; probably not worth it).

## Justification
Same goal as the sub-area maps (user, 2026-12-07): DS2's own automap pictures as the areas' maps.
