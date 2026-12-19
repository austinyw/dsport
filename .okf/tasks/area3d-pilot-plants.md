---
type: task
title: 'Art 3D: the plants D1RG02''s render leaves out'
description: 'The pilot render places only cacti (138, found by colour) and boulders; D1RG02''s other vegetation (scrub, bushes, dead trees, grass tufts, whatever DS drew) is missing. Survey what DS shows, add kit plants, place them from the layout.'
status: draft
task_state: rejected
parent: area3d-pilot
priority: 8
size: M
depends_on: [/tasks/area3d-pilot.md, /tasks/ie-area-art-reference.md]
touches: [tools/blender/area_scene.py, tools/blender/area_kit.py, tools/area3d_layout.py, art/area3d/]
tags: [art, areas, blender, ds1]
reads: [.okf/reference/ie-area-art.md]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T23:00:00Z
---

# Art 3D: the plants D1RG02's render leaves out

## Why
User review of the pilot shots (2026-12-12, `art/area3d/D1RG02/shots/entry_before.png` vs `entry_after.png`): fine for a proof of concept and the lighting is better, but "there's a lot of missing plants". `tools/area3d_layout.py` finds cacti and boulders by colour only, so every other plant DS drew into the background is gone. Landmarks are [area3d-pilot-landmarks](/tasks/area3d-pilot-landmarks.md), cliffs [area3d-cliff-geometry](/tasks/area3d-cliff-geometry.md); this task is the vegetation.

## Do
- Survey D1RG02's DS background: list each kind of plant DS draws (shape, colour, size, where), with a crop sheet in `work/review/area3d-pilot-plants/`.
- Add kit plants for them (`tools/blender/area_kit.py`) and teach `area3d_layout.py` to find them (colour/shape mask) or place them from a hand list in `art/area3d/D1RG02/`.
- Re-shoot the entry before/after pair; keep the full-area renders out of git (user, 2026-12-12).

## Done when
The user agrees the re-shot entry view has the plants DS shows.

## Closed (user, 2026-12-18)
The area3d approach is a dead end (user): on the from-layout renders, D1RG09 had the right geometry but the wrong colours, and D1RG28 the right colours but the wrong geometry (walls wavy where they should be smooth). The user wants a different approach for area art; every open area3d task is closed. The work and shots stay in `art/area3d/` for reference.
