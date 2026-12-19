---
type: task
title: 'Art 3D: straight city walls and clean floor edges from the layout'
description: 'In D1RG28 the rendered brick walls wave along DS''s dithered rim and the earth-path patches have blocky 4 px-cell edges; straighten wall lines and smooth floor class edges in the script.'
status: draft
task_state: rejected
parent: area3d-from-layout
priority: 9
size: S
depends_on: [/tasks/area3d-from-layout.md]
touches: [tools/area3d_layout.py, tools/blender/area_scene.py]
tags: [art, areas, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T12:00:00Z
---

# Art 3D: straight city walls and clean floor edges from the layout

**Opened (agent, 2026-12-18):** from [area3d-from-layout](/tasks/area3d-from-layout.md); only if the user wants it fixed in the script rather than by hand touch-up (question 2 there).

## Why
Built walls read wrong when they wave: `art/area3d/D1RG28/shots/crop_after.jpg` shows the wall line following DS's dithered rim, and the olive earth patches step in 4 px cells.

## Do
- For `profile: wall`, simplify the rim contour (Douglas-Peucker, snap to axis-aligned runs) before `build_cliffs` extrudes it.
- Blend floor classes across a soft edge (a smoothed class share mask into the material) instead of a hard per-cell switch.
- Keep the D1RG02 and D1RG09 renders pixel-identical (diff main vs branch at `--percent 25`).

## Done when
D1RG28's walls run straight and its path edges are soft in a before/after crop, other areas unchanged.

## Closed (user, 2026-12-18)
The area3d approach is a dead end (user): on the from-layout renders, D1RG09 had the right geometry but the wrong colours, and D1RG28 the right colours but the wrong geometry (walls wavy where they should be smooth). The user wants a different approach for area art; every open area3d task is closed. The work and shots stay in `art/area3d/` for reference.
