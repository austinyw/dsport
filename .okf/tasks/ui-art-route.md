---
type: task
title: 'Art: should the UI panels and buttons be redrawn or keep DS''s art?'
description: 'With areas, figures, items and portraits moving to 3D renders, decide whether the 2D UI (stone panels, buttons, paper and bone frames) is redrawn too, or keeps DS''s own art at sharp whole-number scale.'
status: draft
task_state: done
priority: 8
size: S
depends_on: []
touches: [.okf/ideas/art-tools.md]
tags: [art, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art: should the UI panels and buttons be redrawn or keep DS's art?

**Opened (user, 2026-12-11):** part of the 3D art route the user chose (see [area3d-pilot](/tasks/area3d-pilot.md)).

## Needs your input
UI art is 2D by nature, so the 3D route does not obviously cover it. Options:
1. Keep DS's UI art at sharp nearest-neighbour 3x (today); it is crisp, and the upscale trial showed xBRZ only slightly better.
2. Redraw the stone panels and buttons as 3D-rendered materials (a stone slab with bevels rendered flat), matching the new areas.
3. Use xBRZ on the UI (installed 2026-12-11, cleanest on line art in the trial).

## Done when
The user picked one; the pick goes into [Art tools](/ideas/art-tools.md) and becomes a task if it needs work.

## Result (user, 2026-12-11)
Option 2: the stone panels and buttons are redrawn as rendered 3D materials, to match the 3D areas. Work: [ui3d-panels](/tasks/ui3d-panels.md).
