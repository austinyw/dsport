---
type: task
title: 'DS2 region areas get their init picture'
description: 'MAS 61 (D2RG3D, 21625/21626 by gflag[442]) and D2RG32 (21350) show a picture for the whole region; only sub-areas get one now.'
status: draft
task_state: done
verify: [ds2_submap_map]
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

**Result (agent, 2026-12-11):** `build_ds2.region_picture` gives D2RG32 BMP 21350 and D2RG3D BMP 21626 as their map (build log: `region map picture`); `ds2_submap_map` asserts both MOS fit the 672x582 map control and shoots D2RG3D's map (PASS).

## Notes (agent, 2026-12-11)
- Did not wait for ds2-submap-region-remainder: whatever it decides, the region areas D2RG32 and D2RG3D stay the areas the scripts name, and their picture is the whole region's, so it does not depend on the remainder split. If that task drops D2RG3D, `REGION_BMPS` goes with it.
- `mas061.gpl` 0x0d2: `IF(gflag[442])` shows bmp 0 (21625), ELSE bmp 1 (21626). No GPL in extract/ds2/gpl assigns `gflag[442]` (only reads: GPL 196, 197, 209, 210, 228), so a new game always sees 21626; no runtime swap needed.
- `build_ds2.region_picture` reuses `submap_picture`'s canvas with the whole region as the rect, after the split (the sub-areas cut their minimaps from the region's tile map first).

## Justification
Same goal as the sub-area maps (user, 2026-12-07): DS2's own automap pictures as the areas' maps.
