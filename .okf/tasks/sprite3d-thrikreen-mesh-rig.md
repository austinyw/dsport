---
type: task
title: 'Rendered sprites: rig the two generated thri-kreen meshes at their own joints'
description: 'The Pixal3D stocky and slim thri-kreen meshes look right at rest but tear on the scripted figure''s bones; place the bones at each mesh''s own joints, keep the bone names, and carry the eyes and wristbands into the colour roles.'
status: draft
task_state: open
parent: sprite3d-image-to-mesh-trellis-run
priority: 7
size: M
depends_on: [/tasks/sprite3d-image-to-mesh-trellis-run.md]
touches: [tools/blender/mesh_to_figure.py, tools/blender/render_sprites.py, tools/sheet_to_mesh.py]
verify_none: art tooling and review shots only; no build input changes until a figure is called final
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Rendered sprites: rig the two generated thri-kreen meshes at their own joints

**Why:** the user wants both thri-kreens as separate models, stocky as the default (2026-12-17). [sprite3d-image-to-mesh-trellis-run](/tasks/sprite3d-image-to-mesh-trellis-run.md) made both meshes, and by eye they match their sheets at rest. `mesh_to_figure.py` weights them to the scripted figure's rest-pose bones, whose joints lie elsewhere, so its sheets (`figure_stocky/sheet.png`, `figure_slim/sheet.png` there) show limbs folding in stand and walk, a foot apart from its leg (stocky), and webs between arms in the attack pose.

## Do
1. Move the two scripts (`views.py`, `mesh.py`) from the main checkout's `work/review/sprite3d-image-to-mesh-trellis-run/` into the repo as one tool (e.g. `tools/sheet_to_mesh.py`). `views.py` needs scipy, which `.venv` does not have (it was run with ComfyUI's `python_embeded`): replace that use or keep running it there.
2. Give each mesh its own joint table (shoulders, elbows, wrists, hips, knees, ankles, neck, abdomen root; read from the front and side renders), with the FIGURES bone names, so the keyed sequences still drive it. The slim one's upper arms rest raised, so its rest pose differs from the sequences' zero pose: pose it back first or correct per bone.
3. Weight along bones so one arm never pulls another arm, the torso or a leg.
4. Roles: eyes and wristbands are lost today (each face takes its main bone's role). Take them from the baked texture's colours (blue eyes, grey bands).
5. Render the stance set beside the scripted figure.

## Done when
Both meshes stand, walk and attack with no torn or webbed limbs in the shots, eyes and bands keep their own role, and a short `needs-user` task asks the user to judge the look.
