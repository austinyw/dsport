---
type: task
title: 'Art 3D: generate each area''s Blender scene from the DS tile layout'
description: 'Turn an area''s DS tile grid and objects into a Blender scene automatically (tile class to terrain height and kit material, objects to kit props), ready for hand touch-ups and rendering, so all DS1 and DS2 areas can follow the pilot.'
status: draft
task_state: done
priority: 8
size: M
depends_on: [/tasks/area3d-pilot.md, /tasks/ie-area-art-reference.md]
touches: [tools/blender/area_scene.py, tools/blender/area_kit.py, tools/area3d_layout.py, art/area3d/]
tags: [art, areas, blender]
reads: [.okf/reference/ie-area-art.md]
verify_none: art tooling only; the renders are not built into any game yet (area3d-apply-from-layout does that)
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


## Result so far (2026-12-18)
The script path works for two more areas; the user has to look at the renders (the "Done when" needs it).
- `tools/area3d_layout.py <area.png> art/area3d/<AREA> --preview` with a per-area `AREAS` profile, then
  `blender --background --factory-startup --python tools/blender/area_scene.py -- art/area3d/kit.blend art/area3d/<AREA> out.png [--percent 25 | --border x0 y0 x1 y1]`.
- D1RG09 (wilderness): mauve outcrops and the plateau ring on pale flats, strata cliffs, cacti from the art.
- D1RG28 (city): red brick walls (plumb `wall` profile, 2.49 m), pink flagstone floors, olive earth paths.
- D1RG02 (pilot) still renders pixel-identical: main's and this branch's `area_scene.py` at 25 % differ by max 0 per channel.
- Kit rebuilt with the new `flagstone_pink` class (23 materials, 11 props).

## For the user
Look at the before/after shots (DS's art vs the render, same window):
- `art/area3d/D1RG09/shots/overview_before.jpg` / `overview_after.jpg` (whole area at 25 %), `crop_before.jpg` / `crop_after.jpg` (1280x720 at full size, the central outcrop).
- `art/area3d/D1RG28/shots/` the same (crop: the central courtyard).
Questions:
1. Do both read as the same places? Anything wrong before hand touch-up?
2. D1RG28: the olive earth patches have blocky 4 px-cell edges, and the wall lines follow DS's dithered rim so they wave instead of running straight. Fix in the script ([area3d-city-walls-straight](/tasks/area3d-city-walls-straight.md)) or leave for hand touch-up?
3. On approval, build them into DS1 ([area3d-apply-from-layout](/tasks/area3d-apply-from-layout.md)).

## Closed (user, 2026-12-18)
The area3d approach is a dead end (user): on the from-layout renders, D1RG09 had the right geometry but the wrong colours, and D1RG28 the right colours but the wrong geometry (walls wavy where they should be smooth). The user wants a different approach for area art; every open area3d task is closed. The work and shots stay in `art/area3d/` for reference.
