---
type: task
title: 'Art 3D: rebuild the D1RG02 canyon in Blender as the area pilot'
description: 'Model one DS1 area (the D1RG02 canyon) in Blender, render it at the figures camera and light, and build it into the game as TIS/WED over the unchanged DS layout, as the proof of the 3D art route.'
status: draft
task_state: done
priority: 8
size: L
depends_on: [/tasks/area3d-kit.md]
touches: [tools/blender/, art/]
tags: [art, areas, blender, ds1]
verify: [move_trigger, click_jasmine]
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

## Pilot built (2026-12-11, worker)
- Steps (all committed, the build uses them): `tools/area3d_layout.py` (DS's area png -> `art/area3d/D1RG02/layout.npz` + `props.json`), `tools/blender/area_scene.py` (kit materials and props, the figures' camera and style.json's sun; the whole 6144x4736 area renders in about 7 s on EEVEE), `tools/area3d_apply.py` (render -> `patches/ds1/areas/D1RG02.png`, `_doors.png`, `_mini.png`). How it maps DS's 3/4 mesas to 3D: `.okf/ideas/art-tools.md`, "Area pilot".
- The search map, walls, exits, doors and actors are unchanged (only the three art pngs are patched); the build log shows "3 patch files". In-game sand colour at the Entry spot: 133/80/55 (patch png 141/91/56), so the palette came through intact.
- Shots, party at D1RG02's Entry (3016, 2502), 1280x720 in game: `art/area3d/D1RG02/shots/entry_before.png` (main's build) and `entry_after.png` (this build), taken with `harness.py --prove build/pilot/area3d_shot.json` (a shot-only scenario, not added to the suite).
- Not in the render yet: the tents, crate, skeleton, bone ladder, arch ruin, cave mouth, bone circles and egg clusters (only terrain, 138 cacti and 11 boulders); the bridge's door tiles keep DS's pixels. Follow-ups: [area3d-pilot-landmarks](/tasks/area3d-pilot-landmarks.md), [area3d-cliff-geometry](/tasks/area3d-cliff-geometry.md).
- The tilemap png is 18.5 MB (DS's was 1.3 MB).

## Open questions (user)
1. Do you approve the after shot as the route's direction (the task's "Done when")? If not, what reads worst: the flat panel cliffs, the striped sand, the dark cacti, or the missing landmarks?
2. Is an 18.5 MB committed png per area acceptable (32 DS1 areas would be about 0.5 GB of history per full re-render)? The other way is to commit only the layout and keep renders out of git, which needs Blender at build time (the task rules that out for players, not for us).

## User answer (2026-12-12)
Question 2: do not commit the full-area renders (as with other large files) for now; only the layout, props and the two small shots are in git. Question 1 still open: the user reviews `art/area3d/D1RG02/shots/entry_before.png` vs `entry_after.png`.
Question 1 (user, 2026-12-12): approved as a proof of concept ("fine for a pilot"); the lighting is better than DS's, but a lot of plants are missing and there is much to improve. Plants filed as [area3d-pilot-plants](/tasks/area3d-pilot-plants.md); landmarks and cliffs were already [area3d-pilot-landmarks](/tasks/area3d-pilot-landmarks.md) and [area3d-cliff-geometry](/tasks/area3d-cliff-geometry.md).
