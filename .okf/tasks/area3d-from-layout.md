---
type: task
title: 'Art 3D: generate each area''s Blender scene from the DS tile layout'
description: 'Turn an area''s DS tile grid and objects into a Blender scene automatically (tile class to terrain height and kit material, objects to kit props), ready for hand touch-ups and rendering, so all DS1 and DS2 areas can follow the pilot.'
status: draft
task_state: in-progress
priority: 8
size: M
depends_on: [/tasks/area3d-pilot.md, /tasks/ie-area-art-reference.md]
touches: [tools/blender/area_scene.py, tools/blender/area_kit.py, tools/area3d_layout.py, art/area3d/]
tags: [art, areas, blender]
reads: [.okf/reference/ie-area-art.md]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art 3D: generate each area's Blender scene from the DS tile layout

**Opened (user, 2026-12-11):** part of the 3D art route the user chose (see [area3d-pilot](/tasks/area3d-pilot.md)).

## Why
Modelling every area by hand is too slow; DS's own layout already says where sand, rock, cliffs and objects are.

## Do
- Blender runs headless, no Blender MCP or kiln (see [area3d-pilot](/tasks/area3d-pilot.md)).
- From the pilot, write the steps down as a script: tile class to terrain height and [area3d-kit](/tasks/area3d-kit.md) material, cliff edges to cliff meshes, objects to props, the camera and light from `art/style.json`.
- Run it on two more areas (another wilderness area and a city area) and show the user the renders before any hand touch-up.

## Done when
Two areas other than the pilot come out of the script recognisably right, and the user has seen them.
