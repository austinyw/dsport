---
type: task
title: 'Art 3D: rebuild the D1RG02 canyon in Blender as the area pilot'
description: 'Model one DS1 area (the D1RG02 canyon) in Blender, render it at the figures camera and light, and build it into the game as TIS/WED over the unchanged DS layout, as the proof of the 3D art route.'
status: draft
task_state: open
priority: 8
size: L
depends_on: [/tasks/area3d-kit.md]
touches: [tools/blender/, art/]
tags: [art, areas, blender, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art 3D: rebuild the D1RG02 canyon in Blender as the area pilot

**Opened (user, 2026-12-11):** after the upscale sheets ("they all look pretty bad"), the user chose to rebuild the art in 3D with Blender, and approved this task list.

## Why
The canyon is where DS1's art looked worst under every scaler (its rim pieces were drawn upside down, and after [ds1-canyon-edges-upside-down](/tasks/ds1-canyon-edges-upside-down.md) the SW-NE ones are still mirrored left-right, left for this route to replace). A real 3D canyon rendered at the game's camera proves the route on the hardest case.

## Do
- Blender runs headless (user, 2026-12-11, chosen for [area3d-kit](/tasks/area3d-kit.md)): a script under `tools/blender/` run as `blender.exe --background --factory-startup --python tools/blender/<script>.py -- <args>` (Blender 5.3 in `C:\Program Files\Blender Foundation\Blender 5.3\`), checked by viewing its rendered PNGs, as `area_kit.py` and `render_sprites.py` do. Do not ask to turn the Blender MCP or blender-kiln back on (switched off 2026-12-11 to save tokens); only if the user asks: `claude plugin enable blender-kiln@blender-kiln`, `claude mcp add blender -s user -- uvx mcp-for-blender`, restart Claude.
- Build the scene from the area's own layout (tile grid, cliffs, objects) with the [area3d-kit](/tasks/area3d-kit.md) materials and props; cliffs show only their south faces.
- Render orthographic from the south at the camera and light of `art/style.json` (`camera`, `light`: 50 degrees, upper-left sun), at the port's 3x area scale, so rendered figures stand in it correctly.
- Cut the render into the area's TIS/WED (`tools/ie/formats.py` writers) over the unchanged search map, walls and exits; commit the render output (players never run Blender, as in sprite3d-build-route).
- Shots: the same spot before and after, with the party standing in it.

## Done when
The user approves the shot, the build uses the rendered area, and the gate passes.
