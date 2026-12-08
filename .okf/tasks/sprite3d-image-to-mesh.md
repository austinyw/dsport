---
type: task
title: 'Rendered sprites: image-to-3D base meshes in ComfyUI (TRELLIS)'
description: 'Turn approved concept sheets into base meshes with a local image-to-3D model in ComfyUI, clean them in Blender to fit the rig contract, render them, and compare with the scripted and kiln-built figures.'
status: draft
task_state: open
priority: 8
size: M
depends_on: [/tasks/art-painted-comfyui-install.md, /tasks/art-concept-sheets.md]
touches: [tools/blender/]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Rendered sprites: image-to-3D base meshes in ComfyUI (TRELLIS)

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

## Context
- The optional image-to-3D node pack in [art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md). TRELLIS (v1, MIT) fits 16 GB VRAM; TRELLIS.2 needs about 20-22 GB and uses RMBG-2.0 (CC BY-NC 4.0), so not locally. Hunyuan3D 2.x only if its regional licence terms allow the user's location.
- Same goal as [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md) by another route: the two results go on one comparison sheet.

## Do
1. Generate a mesh from each approved concept sheet (thri-kreen first).
2. In Blender (headless script under `tools/blender/`): scale to the figure's height, decimate to a sprite-size budget, rig to the mannequin bone names, assign the clown-colour material roles.
3. Render the stance set; shots next to the scripted figure and the kiln one in `work/review/sprite3d-image-to-mesh/`.

## Done when
The comparison sheet exists, with the time and licence of each route, and a short `needs-user` task asks which route to keep.
