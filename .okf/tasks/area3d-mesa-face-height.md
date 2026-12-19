---
type: task
title: 'Art 3D: read each mesa''s face height from the DS area instead of a fixed 64 px'
description: 'tools/area3d_layout.py lifts every mesa by DS''s 64 px face; measure each footprint''s south face in the area png and lift it by its own height.'
status: draft
task_state: rejected
parent: area3d-cliff-geometry
priority: 9
size: S
depends_on: [/tasks/area3d-cliff-geometry.md]
touches: [tools/area3d_layout.py, tools/blender/area_scene.py]
tags: [art, areas, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T23:00:00Z
---

# Art 3D: per-mesa face height

## Why
[area3d-cliff-geometry](/tasks/area3d-cliff-geometry.md) gave the cliffs real geometry, but every mesa still stands 4.98 m (DS's 64 px face, `cliff` in `layout.npz`). The task asked for the face height read per mesa if DS's faces differ; that was not measured. Justification: a mesa whose painted face is taller or shorter than 64 px puts its 3D top off DS's top, so walkable edges and the search map drift apart.

## Do
- In `tools/area3d_layout.py`, measure the south face band (cliff-coloured rows below each top) per connected footprint in D1RG02's png; if they differ, store a height per footprint and have `area_scene.py` lift each one (heightfield and `build_cliffs` rows) by its own.

## Done when
The measured face heights are recorded in this task; if any differ from 64 px, the render lifts those mesas by their own height and a shot shows the top on DS's top.

## Closed (user, 2026-12-18)
The area3d approach is a dead end (user): on the from-layout renders, D1RG09 had the right geometry but the wrong colours, and D1RG28 the right colours but the wrong geometry (walls wavy where they should be smooth). The user wants a different approach for area art; every open area3d task is closed. The work and shots stay in `art/area3d/` for reference.
