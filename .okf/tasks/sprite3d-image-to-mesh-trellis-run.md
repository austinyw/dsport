---
type: task
title: 'Rendered sprites: run TRELLIS on the approved thri-kreen sheet and compare routes'
description: 'With TRELLIS installed in ComfyUI and a thri-kreen concept sheet approved, generate the mesh, fit it with tools/blender/mesh_to_figure.py, and put it next to the scripted and kiln figures on one sheet with the time and licence of each route.'
status: draft
task_state: done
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

## Result (2026-12-17)
Done with Pixal3D multi-view (built into ComfyUI 0.48.0) instead of TRELLIS v1 (user's OK). Files in `work/review/sprite3d-image-to-mesh-trellis-run/`: `stocky_3view.glb`, `slim_3view.glb` (about 200,000 faces, 2048 texture), `compare.png` (rows: stocky 3 views, stocky 4 views, slim 3, slim 4; columns: front, 3/4, left, back, right), scripts `views.py`, `mesh.py`, `turn.py`.
- **Time and memory**: 46 s (stocky) and 36 s (slim) at resolution 1536; the whole card peaked at 13.1 GB of 16 GB.
- **Views**: front, left and back from the sheet. A sheet's left-facing profile goes in the node's `left` slot; in `right` the figure grew eyes on its back (`test_dir.png`). Adding the mirrored profile as `right` gave extra feet and lower legs, so use three views.
- **Look**: by eye both match their sheets, with four clawed arms. Colours are browner than the paintings, and the stocky one's eyes are partly green.
- **On the rig**: not usable yet. `mesh_to_figure.py` at 8000 faces tears and folds the limbs of both, because its bones sit at the scripted figure's joints. Follow-up: [sprite3d-thrikreen-mesh-rig](/tasks/sprite3d-thrikreen-mesh-rig.md).
- **Licences**: in [sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md). The kiln route still has no mesh to compare.
- **No route-choice task filed**: the user asked for both models, so this route goes on.

## Four more sheets tried (2026-12-17)
Same scripts and settings, three views each; files in `work/review/sheet-to-mesh-test/` (`compare.png`: front, 3/4, left, back, right). Judged by eye.
- **Good**: the ssurran (tail and sash right) and the human hermit (face, beard, clothes), both browner than the paintings.
- **Broken**: the giant spider (the abdomen splits into a shell and a second body, pieces of leg float) and the bone bed (extra bone posts, the pillow and a post float).
- **Likely cause, not tested**: the node assumes level cameras at 90 degrees and one scale, and those two sheets are painted from above. So this route suits standing figures; low creatures and furniture would need level side views.
