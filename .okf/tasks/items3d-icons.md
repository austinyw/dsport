---
type: task
title: 'Art 3D: render item icons and ground sprites from the gear models'
description: 'Render inventory icons and ground (dropped) sprites for DS1 items from the Blender gear models, so items match the rendered figures that carry them.'
status: draft
task_state: open
priority: 8
size: M
depends_on: [/tasks/sprite3d-gear-models.md]
touches: [tools/blender/, art/, tools/items.py]
tags: [art, items, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art 3D: render item icons and ground sprites from the gear models

**Opened (user, 2026-12-11):** part of the 3D art route the user chose (see [area3d-pilot](/tasks/area3d-pilot.md)); replaces the upscaled icons of the rejected art-portraits-icons-rescale.

## Do
- Blender runs headless, no Blender MCP or kiln (see [area3d-pilot](/tasks/area3d-pilot.md)).
- Render each gear model ([sprite3d-gear-models](/tasks/sprite3d-gear-models.md)) as a 32x32 inventory icon (three-quarter view, `art/style.json` light) and as a ground sprite at the area camera; items without a model keep their DS icon and get listed.
- Commit the renders under `art/` and have `items.py` use them; a shot of an inventory before and after.

## Done when
The shot is shown to the user, the build uses the renders, and the gate passes.
