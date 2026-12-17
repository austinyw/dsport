---
type: task
title: 'Rendered sprites: run TRELLIS on the approved thri-kreen sheet and compare routes'
description: 'With TRELLIS installed in ComfyUI and a thri-kreen concept sheet approved, generate the mesh, fit it with tools/blender/mesh_to_figure.py, and put it next to the scripted and kiln figures on one sheet with the time and licence of each route.'
status: draft
task_state: open
priority: 8
size: M
parent: sprite3d-image-to-mesh
depends_on: [/tasks/sprite3d-image-to-mesh.md, /tasks/art-concept-sheets-pick.md]
touches: [tools/blender/mesh_to_figure.py]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Rendered sprites: run TRELLIS on the approved thri-kreen sheet and compare routes

**Opened (worker, 2026-12-12):** the part of [sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md) that waits on the user (image-to-3D node pack installed, a concept sheet approved, ComfyUI running before a worker claims it).

## Context
- `tools/blender/mesh_to_figure.py --mesh FILE.glb --body thrikreen` already does the Blender half (fit, decimate, weights to the FIGURES bones, roles, renders, `sheet.png`); checked only on `--standin`. Expect: the glTF front may need `--turn`; fused limbs web in the attack pose; thin role details (eyes, strap) vanish at 3000 faces, so try `--faces` up to about 8000 and see if the role pass keeps them.
- Kiln route: [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md); if it still has no mesh, the sheet shows TRELLIS vs scripted only and says so.

## Do
1. Queue TRELLIS on the approved thri-kreen sheet's front view (a ComfyUI graph through `tools/art_style.py`'s HTTP runner); time it.
2. `mesh_to_figure.py` into `work/review/sprite3d-image-to-mesh-trellis-run/`, and the kiln mesh too if there is one.
3. Add the time and licence of each route to the sheet's notes, then file a short `needs-user` task asking which route to keep.

## Done when
The comparison sheet and the route-choice task exist.

## Update (user, 2026-12-17)
Make two models: the stocky thri-kreen (`art/turnaround_sheets/ds1_00291_thrikreen_stocky.jpg`, the default) and the slim one (`ds1_00291_thrikreen_slim.jpg`). Which image-to-3D model to use is being settled in [sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md) ("User answer and tool check"); nothing is installed yet, so don't claim this before that.
