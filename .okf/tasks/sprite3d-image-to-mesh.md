---
type: task
title: 'Rendered sprites: image-to-3D base meshes in ComfyUI (TRELLIS)'
description: 'Turn approved concept sheets into base meshes with a local image-to-3D model in ComfyUI, clean them in Blender to fit the rig contract, render them, and compare with the scripted and kiln-built figures.'
status: draft
task_state: done
priority: 8
size: M
depends_on: [/tasks/art-painted-comfyui-install.md, /tasks/art-concept-sheets.md]
touches: [tools/blender/mesh_to_figure.py]
verify_none: a new dev-only Blender script (not a build input, nothing in game changes); checked by its stand-in run and sheet.png in work/review/sprite3d-image-to-mesh/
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

## Progress (worker, 2026-12-12)
- **Step 2 done**: `tools/blender/mesh_to_figure.py -- <out> (--mesh FILE.glb|.obj | --standin) [--body thrikreen] [--faces 3000] [--turn DEG]` imports a generated mesh, welds glTF's split vertices, fits it to the scripted figure's height and footprint, decimates it to the face budget, weights each vertex to its two nearest part-carrying FIGURES bones (so the bone names are render_sprites.py's own and all its keyed sequences drive it), gives each face the clown-colour role material of the scripted parts on its main bone, and renders scripted vs mesh (lit + role pass) in five poses, plus `sheet.png` and `mesh_to_figure.json` (faces, scale, seconds per step).
- **Checked on a stand-in** (`--standin`: the scripted thri-kreen's parts joined and voxel remeshed into one surface, as an image-to-3D model returns): `work/review/sprite3d-image-to-mesh/sheet.png`, 46688 -> 3000 faces, scale 1.021, about 2 s for the whole chain plus renders (Blender 5.3). Stand, turn and walk read close to the scripted figure. Seen: thin role details (eyes metal, strap major) vanish at 3000 faces, so the role pass keeps only chitin skin and minor; and where the remesh fused the hanging arms to the torso, the attack pose stretches a web between them. A TRELLIS mesh made from an A-pose concept sheet keeps the arms apart; one made from a pose with arms down would need the arms cut free first.
- **Steps 1 and 3 blocked** (checked 2026-12-12): ComfyUI not answering on 8188 (`art_style.py --check`), no image-to-3D node pack in `ComfyUI\custom_nodes` (only controlnet_aux, IPAdapter_plus, UltimateSDUpscale, manager), no concept sheet approved yet ([art-concept-sheets-pick](/tasks/art-concept-sheets-pick.md) and [art-concept-thrikreen-four-arms](/tasks/art-concept-thrikreen-four-arms.md) both needs-user), and the kiln route has no mesh either ([sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md) needs-user).

## Open questions (user)
1. Install an image-to-3D node pack in ComfyUI? TRELLIS v1 (MIT) is the one that fits 16 GB VRAM; Hunyuan3D 2.x only if its licence terms allow your location. Report the node pack and model file names in [art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md).
2. Approve a thri-kreen concept sheet (A-pose, arms apart), so TRELLIS gets a clean input.
3. Then promote [sprite3d-image-to-mesh-trellis-run](/tasks/sprite3d-image-to-mesh-trellis-run.md) and have ComfyUI running before a worker claims it.

## Update (2026-12-17)
- The ComfyUI concept sheets kept the mannequin look at every setting. Better input for question 2: `art/turnaround_sheets/ds1_00291_thrikreen_stocky.jpg` (hands on all four arms, like the sprite) or `ds1_00291_thrikreen_slim.jpg`. The user still has to pick one.
- Question 1 is still open: `ComfyUI\custom_nodes` has no image-to-3D node pack (checked today).

## User answer and tool check (2026-12-17)
- **Concept (question 2, answered)**: both thri-kreens, as two separate models for different uses; `ds1_00291_thrikreen_stocky.jpg` is the default, `ds1_00291_thrikreen_slim.jpg` the second.
- **Tool (question 1)**: the user allowed installing TRELLIS v1. Found before installing: ComfyUI 0.48.0 has TRELLIS.2 and Pixal3D nodes built in (`comfy_extras/nodes_trellis2.py`), so they need model files only. `Pixal3DMultiViewConditioning` takes front, left, back and right views, and the stock template `3d_pixal3d_multi_views` starts from a four-view turnaround sheet.
- **Download for it** (Comfy-Org/Pixal3D on Hugging Face): `pixal3d_multiview_int8_convrot` 5.58 GB, `dino_v3_L_naf_fp32` 1.22 GB, `trellis_2_shape_vae_bf16` 1.10 GB, `trellis_2_texture_vae_bf16` 0.95 GB; `birefnet.safetensors` is already there.
- **Licences**: Pixal3D, TRELLIS.2 and BiRefNet are tagged MIT. The image encoder is under the DINOv3 License: no claim on outputs and no bar on commercial use found in its text; duties apply only to redistributing the model. So the "TRELLIS.2 needs RMBG-2.0" objection above does not apply to the built-in nodes.
- **VRAM**: not known for 16 GB. The 20-22 GB above was not measured on these int8 files, and no official figure was found; a run has to show it.
- **TRELLIS v1**: its ComfyUI wrapper (smthemex/ComfyUI_TRELLIS) was last pushed 2025-08-17, and `spconv` has Windows wheels for CUDA 12.6 but no cu130 package, while this ComfyUI runs torch 2.14.1+cu130. It would need its own Python environment.

## Result (2026-12-17)
Done: both open questions are answered and both meshes exist ([sprite3d-image-to-mesh-trellis-run](/tasks/sprite3d-image-to-mesh-trellis-run.md)). Rigging them is [sprite3d-thrikreen-mesh-rig](/tasks/sprite3d-thrikreen-mesh-rig.md).
