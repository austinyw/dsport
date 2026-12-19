---
type: task
title: 'Art 3D: build the D1RG09 and D1RG28 renders into DS1'
description: 'Once the user approves the area3d-from-layout renders, apply them to DS1 with area3d_apply.py (palette, door tiles, minimap) as the pilot did for D1RG02.'
status: draft
task_state: rejected
parent: area3d-from-layout
priority: 8
size: S
depends_on: [/tasks/area3d-from-layout.md]
touches: [tools/area3d_apply.py, patches/ds1/areas, art/area3d/]
tags: [art, areas, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T12:00:00Z
---

# Art 3D: build the D1RG09 and D1RG28 renders into DS1

**Opened (agent, 2026-12-18):** from [area3d-from-layout](/tasks/area3d-from-layout.md), waits for the user's approval of its renders.

## Why
The script now renders D1RG09 (wilderness) and D1RG28 (city) from their own layout; players only see them once they are built into the game like the D1RG02 pilot.

## Do
- Full-size render of each area (`area_scene.py` without `--percent`), then `tools/area3d_apply.py render.png work/ds1/src/areas/<AREA>.yaml patches/ds1/areas` (see "Area pilot" in `.okf/ideas/art-tools.md`).
- Check doors in D1RG28 (city doors keep DS's own pixels in the door tiles) and the minimap.
- A harness shot scenario per area (like `art/area3d/D1RG02/shots/area3d_shot.json`) with before/after shots.

## Done when
Both areas show the rendered art in DS1 with walls, exits and doors unchanged, proven by a scenario shot.

## Closed (user, 2026-12-18)
The area3d approach is a dead end (user): on the from-layout renders, D1RG09 had the right geometry but the wrong colours, and D1RG28 the right colours but the wrong geometry (walls wavy where they should be smooth). The user wants a different approach for area art; every open area3d task is closed. The work and shots stay in `art/area3d/` for reference.
