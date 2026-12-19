---
type: task
title: 'Area scenes: D1RG09 and D1RG28 end to end (iso data, modeled scene, render, play-test)'
description: 'Take the two pilot areas through the whole route: iso data, modeled 3D scene, render, in-game play-test, and a user review against BG2 AR0017/AR0046, before the route is rolled out to every area.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/area-iso-pilot-data.md, /tasks/area-scene-pipeline.md, /tasks/area-scene-feature-inventory.md]
touches: [tests/scenarios]
tags: [areas, art, ds1, needs-quiet]
verify_none: 'art pilot: proof is the user review and the play-test save'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T23:00:00Z
---

# Area scenes: D1RG09 and D1RG28 end to end (iso data, modeled scene, render, play-test)

**Opened (user, 2026-12-18).** Area art direction: every DS area becomes a BG2-style pre-rendered isometric 3D background (reference `extract/ie/bg2/areas/AR0017.png`, `AR0046.png`; see [IE area art](/reference/ie-area-art.md), reference only, never shipped). The user chose to assemble a modeled 3D scene per area, and **to change DS's layout to isometric**: non-walkable/search data and script data are re-projected to match. The old area3d approach (Blender scene generated tile by tile from the DS layout) was closed as a dead end ([area3d-from-layout](/tasks/area3d-from-layout.md): D1RG09 right geometry, wrong colours; D1RG28 right colours, wavy walls). Pilot areas: D1RG09 (exterior) and D1RG28 (city).

## Approach
- Render both areas with the pipeline; put them in a build with the iso data.
- Play-test with a ready save in each area (memory: play-tests come with a save); the area-iso-pilot-data scenarios still pass on the rendered build.
- Side-by-side shots for the user: DS original, render, BG2 reference.

## Done when
The user has reviewed both areas, and their verdict plus the timings decide the roll-out batch tasks (filed then).
