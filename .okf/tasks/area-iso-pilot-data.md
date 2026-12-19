---
type: task
title: 'Areas in isometric: D1RG09 and D1RG28 data built iso with a placeholder background'
description: 'Build the two pilot areas in iso mode with a plain background drawn from the projected walkable grid, and prove with scenarios that routes, doors, triggers, entrances and script box tests still work.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/area-iso-projection.md]
touches: [tools/rgn2area.py, tests/scenarios]
tags: [areas, art, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T23:00:00Z
---

# Areas in isometric: D1RG09 and D1RG28 data built iso with a placeholder background

**Opened (user, 2026-12-18).** Area art direction: every DS area becomes a BG2-style pre-rendered isometric 3D background (reference `extract/ie/bg2/areas/AR0017.png`, `AR0046.png`; see [IE area art](/reference/ie-area-art.md), reference only, never shipped). The user chose to assemble a modeled 3D scene per area, and **to change DS's layout to isometric**: non-walkable/search data and script data are re-projected to match. The old area3d approach (Blender scene generated tile by tile from the DS layout) was closed as a dead end ([area3d-from-layout](/tasks/area3d-from-layout.md): D1RG09 right geometry, wrong colours; D1RG28 right colours, wavy walls). Pilot areas: D1RG09 (exterior) and D1RG28 (city).

## Approach
- Placeholder background: the projected cell grid drawn flat (walkable / blocked / door / trigger in distinct colours, cell outlines), so the data can be checked before any art exists.
- Scenarios on both areas, iso vs DS: walk the same entrance -> exit routes, open the doors, fire each trigger region, and run one script box test per area (D1RG28's guards or another script that tests a box).
- Record what moved: area size, entrance points, any data that would not project cleanly.

## Done when
Both areas load iso in the game, the scenarios pass in iso mode, and the Result lists anything the projection could not carry.
