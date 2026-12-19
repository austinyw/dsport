---
type: task
title: 'Art 3D: model D1RG02''s landmarks (tents, arch ruin, skeleton, bridge, cave mouth)'
description: 'The pilot render keeps only terrain, cacti and boulders; model the area''s one-off landmarks in the kit and place them, including the bridge doors (DOOR1109/1110) whose tiles still show DS''s art.'
status: draft
task_state: rejected
parent: area3d-pilot
priority: 8
size: M
depends_on: [/tasks/area3d-pilot.md, /tasks/ie-area-art-reference.md]
touches: [tools/blender/area_scene.py, tools/blender/area_kit.py, art/area3d/, patches/ds1/areas/]
tags: [art, areas, blender, ds1]
reads: [.okf/reference/ie-area-art.md]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T20:00:00Z
---

# Art 3D: model D1RG02's landmarks

## Why
[area3d-pilot](/tasks/area3d-pilot.md) rebuilt D1RG02 from its layout: mesas, salt flats, gold sand, cacti and boulders (`tools/area3d_layout.py` finds those by colour). The one-off scenery DS baked into the background is gone from the render: the camp's three tents and the chest-like crate (north-west), the bone skeleton and the bone ladder (north), the white arch ruin (centre), the bridge (south, the closed-door tiles of DOOR1109/1110, which keep DS's own pixels so the door states still match), the cave mouth under the centre mesa, the bone circles and the yellow egg clusters on the cliffs.

## Do
- Add props for them to `tools/blender/area_kit.py` (or a scene-local set in `area_scene.py`), placed from a hand list in `art/area3d/D1RG02/` (area px, foot points).
- Render the bridge open and closed: the tilemap gets the open state, `_doors.png` the closed one (`tools/area3d_apply.py` now copies DS's door tiles in both).

## Done when
The user approves a shot of the camp and of the bridge.

## Closed (user, 2026-12-18)
The area3d approach is a dead end (user): on the from-layout renders, D1RG09 had the right geometry but the wrong colours, and D1RG28 the right colours but the wrong geometry (walls wavy where they should be smooth). The user wants a different approach for area art; every open area3d task is closed. The work and shots stay in `art/area3d/` for reference.
