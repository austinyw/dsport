---
type: task
title: 'Art 3D: redraw the UI panels and buttons as rendered stone, paper and bone'
description: 'Render the UI art (stone panels and buttons, paper and bone frames) from 3D materials in Blender at DS''s layouts and sizes, so the UI matches the 3D areas; both games.'
status: draft
task_state: open
priority: 8
size: M
depends_on: [/tasks/area3d-kit.md]
touches: [tools/blender/, art/, tools/dialogui.py, tools/uimixui.py, tools/startui.py, tools/loadui.py]
tags: [art, ui, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art 3D: redraw the UI panels and buttons as rendered stone, paper and bone

**Opened (user, 2026-12-11):** the user's answer to [ui-art-route](/tasks/ui-art-route.md): option 2, the UI is redrawn as rendered 3D materials to match the 3D areas.

## Do
- Before starting: ask the user to turn the Blender tools back on (see [area3d-pilot](/tasks/area3d-pilot.md)).
- List the UI art the builds use (`dialogui.PANELS`/`BUTTONS`, the UI-mix panels, start and load screens; DS1 BMP 3007/5016/13001/13007, DS2 12003/19003; see [ds2-ui-art-rules](/tasks/ds2-ui-art-rules.md)) with each one's size and slices.
- Model each as a flat slab (stone with bevels and cracks, paper, bone) using the [area3d-kit](/tasks/area3d-kit.md) materials, lit from the upper left (`art/style.json`), rendered straight on at the final 3x size, so nine-slicing and button states still fit.
- Commit the renders under `art/`, have the UI tools use them in place of the DS BMPs, and shoot the dialog panel, an inventory and the start menu before and after, in both games.

## Done when
The user approves the shots, both builds use the renders, and both gates pass.
