---
type: task
title: 'Decide: keep or repaint the magenta pixels of four D2RG3D automap pictures'
description: 'DS2 itself draws BMP 21625/21626/21650/21651 with magenta in palette slots 48..55 (nothing fills them); the user decides whether the port keeps that or repaints them.'
status: draft
task_state: open
parent: ds2-automap-magenta-slots
priority: 9
size: S
touches: [tools/build_ds2.py]
tags: [ds2, ui, palette, needs-decision]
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
