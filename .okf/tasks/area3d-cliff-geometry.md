---
type: task
title: 'Art 3D: real cliff geometry and terrain texture scale for the area renders'
description: 'The pilot''s cliffs are one-quad-tall heightfield walls with a bump texture and the sand ripples read as fine stripes at 3x; give the cliffs strata, ledges and rock in geometry and tune texture scale and contrast.'
status: draft
task_state: proposed
parent: area3d-pilot
priority: 9
size: M
depends_on: [/tasks/area3d-pilot.md]
touches: [tools/blender/]
tags: [art, areas, blender]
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