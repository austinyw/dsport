---
type: task
title: 'Decide: keep or repaint the magenta pixels of four D2RG3D automap pictures'
description: 'DS2 itself draws BMP 21625/21626/21650/21651 with magenta in palette slots 48..55 (nothing fills them); the user decides whether the port keeps that or repaints them.'
status: draft
task_state: done
verify: [ds2_submap_map]
parent: ds2-automap-magenta-slots
priority: 9
size: S
touches: [tools/build_ds2.py]
tags: [ds2, ui, palette]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Keep or repaint the magenta automap pixels in D2RG3D

**Opened (agent, 2026-12-11)** from [ds2-automap-magenta-slots](/tasks/ds2-automap-magenta-slots.md).

That task found that DS2 draws these pixels magenta as well: no code in DSUN.EXE writes slots 48..55 while region 61 is loaded. Pixels per picture in slots 48..55: 21625 206 of 20646, 21626 95 of 20274, 21650 732 of 10286, 21651 647 of 20572. The port matches the original today.

## Open question (user)
Keep the original's magenta (faithful), or repaint those slots in `submap_picture` / `region_picture`? To repaint, either take a neighbouring region's 48..55 ramp (e.g. PAL 58 or PAL 63's red-brown ramps) or use the nearest colour around each pixel. If the answer is to keep it, close this task.

## Justification
Faithful to DS2 now, but the magenta blotches look like a bug to a player.

## Needs the user (worker, 2026-12-12)
The task was promoted to open, but the question above is still unanswered, and only the user can answer it. No code changed. Please pick one:
1. **Keep** (faithful to DS2): close this task as `rejected` / done, no build change.
2. **Repaint from a neighbour ramp**: copy slots 48..55 from another region's palette (e.g. PAL 58 or PAL 63, both red-brown) into `submap_picture` / `region_picture` for region 61 in `tools/build_ds2.py`.
3. **Repaint by nearest colour**: replace each 48..55 pixel with the most common non-48..55 colour around it.
Write the choice here and set `task_state: open` so a worker can do it.

## Decision (user, 2026-12-12)
**Option 2: repaint from a neighbour ramp.** Copy slots 48..55 from a neighbouring region's red-brown ramp (PAL 58 or PAL 63; pick the one closest to the pictures' surrounding colours and say which) into `submap_picture` / `region_picture` for region 61 in `tools/build_ds2.py`; check the four pictures (21625, 21626, 21650, 21651) have no magenta left.

## Result (worker, 2026-12-12)
Done. `tools/build_ds2.py` `RAMP_FROM = {0x3D: 0x3F, 0x3E: 0x3F}`, `RAMP = range(48, 56)`: `submap_picture` / `region_picture` fill the magenta 48..55 slots of regions 61 and 62 (the latter holds 21650/21651, and its PAL is magenta there too) with **region 63's** ramp for the picture only, then quantize to the region palette as before; the area palette (TIS) is unchanged, since the tile canvases also use a few 48..55 pixels (D2RG3D 261, D2RG3E 18).
- **Why PAL 63, not 58**: mean RGB distance between each picture's repainted 48..55 pixels and the non-48..55 pixels within 2 px of them, 63 vs 58: 21625 31.8/17.9, 21626 25.2/37.0, 21650 20.4/29.4, 21651 29.6/41.5; pixel-weighted sum 43029 vs 55573 (scratch `build/ramp.py`). 63 is nearer for 3 of 4 pictures and overall.
- **Check** (magenta (252,0,252) pixels in `work/ds2/src/areas/*_mini.png`, before = main e2589410, after = this build): D2RG3D (21626) 855 -> 0, D23E00 732 -> 0, D23E01 647 -> 0, D23E02 5823 -> 0 (a fifth region-62 picture, fixed by the same fill). 21625 is never shown (no GPL sets gflag[442]). Tile-drawn minimaps unchanged (D2RG36 115, D23A11 5, ... -> follow-up [ds2-tile-minimap-magenta](/tasks/ds2-tile-minimap-magenta.md)).
- Doc: area-conversion.md, DS2 sub-area maps, **Repaint**.
