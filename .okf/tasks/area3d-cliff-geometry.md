---
type: task
title: 'Art 3D: real cliff geometry and terrain texture scale for the area renders'
description: 'The pilot''s cliffs are one-quad-tall heightfield walls with a bump texture and the sand ripples read as fine stripes at 3x; give the cliffs strata, ledges and rock in geometry and tune texture scale and contrast.'
status: draft
task_state: done
parent: area3d-pilot
priority: 9
size: M
depends_on: [/tasks/area3d-pilot.md, /tasks/ie-area-art-reference.md]
touches: [tools/blender/]
tags: [art, areas, blender]
reads: [.okf/reference/ie-area-art.md]
verify_none: 'art only (D1RG02 render and the scene script); judged by the user from the before/after shots, no behaviour to test'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T20:00:00Z
---

# Art 3D: cliff geometry and texture scale

## Why
In [area3d-pilot](/tasks/area3d-pilot.md) `tools/blender/area_scene.py` builds the terrain as one heightfield on a 4 px (1x) grid: a cliff is the single row of steep faces between the floor and the raised footprint, so it reads as flat panels with strata painted on, and every mesa has the same 5 m height (DS's 64 px face). The kit's sand ripples (about 0.25 m) are fine stripes at the game's scale; the scene halves the kit's colour spread (`CONTRAST`) as a stopgap.

## Do
- Cliffs: extrude the footprint outline as its own mesh with several rows, displaced in and out (ledges, fallen rock at the foot), with the face height read per mesa if DS's faces differ.
- Terrain: try coarser, softer ripples and some large-scale colour variation; compare at 1280x720 in game.

## Done when
The user prefers the new shot to the pilot's.

## Result (2026-12-12, needs-user)
- Cliffs: `build_cliffs` in `tools/blender/area_scene.py` traces the footprint's rim line (marching squares on the smoothed, jittered footprint), smooths it, and extrudes it as its own mesh in `PROFILE`'s 30 rows: a talus apron sunk into the floor, 12 strata bands that each jut 0.9 cell (about 0.2 m) over the band below (a lit shelf over a shaded undercut), two ledges (46% and 72% up) that come and go along the face, the rim, and a cap folded 3 cells back over the top in the top's class. Column noise (8 cells) pushes the face in and out as buttresses and gullies. The heightfield's own ramp is steeper and stays behind the mesh. 388 small kit boulders in `cliff_face` material lie along the foot. 106,500 cliff faces; the whole area still renders in about 8 s.
- Terrain: ground wave textures at 0.6x the kit's frequency, bump at 0.35x, colour spread at 0.3 (cliff keeps 0.5), and broad light/dark patches (noise 0.04/m, value +-25%); the cliff's strata waves are 0.3x as distorted so the bands sit level.
- Applied: `patches/ds1/areas/D1RG02.png`, `_doors.png`, `_mini.png` re-made by `area3d_apply.py` from the new full render; DS1 built.
- Shots, same spot as the pilot's (D1RG02 Entry 3016,2502, area explored, view held on Player1, 1280x720): `art/area3d/D1RG02/shots/cliff_before.png` (main's build = the pilot) and `cliff_after.png` (this build), taken by `harness.py --prove art/area3d/D1RG02/shots/area3d_shot.json` (shot only, not in the suite).
- Not done: the per-mesa face height. The layout still lifts every mesa by DS's 64 px; checking whether DS's faces differ needs a measuring pass over the area png: proposed as [area3d-mesa-face-height](/tasks/area3d-mesa-face-height.md).

## Open questions (user)
1. Do you prefer `cliff_after.png` to `cliff_before.png` (the task's "Done when")? If not, what reads worst: the strata bands (too regular, too many), the cliff's colour, the ripples (still too striped, or now too soft), or the colour patches (too faint)?

## User answer (2026-12-12)
Question 1: `cliff_after.png` looks better than `cliff_before.png`; approved. Further terrain quality work goes through the painted reference ([IE area art](/reference/ie-area-art.md)) in the other area3d tasks.
