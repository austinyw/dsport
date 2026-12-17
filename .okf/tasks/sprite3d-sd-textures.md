---
type: task
title: 'Rendered sprites: SDXL-painted textures for the worn Athas look'
description: 'Paint worn, dusty textures onto the 3D figures with SDXL guided by depth renders from Blender, baked onto the models so every frame and direction stays consistent, without breaking the recolourable clown-colour regions.'
status: draft
task_state: done
priority: 8
size: M
depends_on: [/tasks/art-painted-comfyui-install.md, /tasks/art-style-spec.md]
touches: [tools/blender/render_sprites.py, tools/blender/paint_views.py, tools/sprite3d_paint.py, tools/grime_review.py, art/style.json]
tags: [art, sprites, blender]
verify_none: 'proven by sprite3d_clown (pilot; harness run on this branch''s build) and pixel checks: --paint is off by default, so the game''s figures are unchanged; painted vs clean role (_id) pass differs in 0.28% / 0.00% of pixels, the run-to-run noise'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Rendered sprites: SDXL-painted textures for the worn Athas look

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

## Context
- [sprite3d-grime-pass](/tasks/sprite3d-grime-pass.md) wants the figures worn and grimy; this is one way to do it.
- Never img2img the rendered frames: 1000-2000 frames per creature would flicker and lose the palette ranges. Paint the model's textures once instead.
- Clown colours ([sprite3d-clown-colours](/tasks/sprite3d-clown-colours.md)): recolourable roles render as a luminance gradient into the IE palette ranges. In those roles a texture may only change brightness (dirt, wear, folds), never hue; colour belongs only to fixed regions.

## Do
1. From Blender render depth (and normal) maps of a figure from front, back and sides.
2. In ComfyUI with the [art-style-spec](/tasks/art-style-spec.md) settings: depth ControlNet + IP-Adapter, paint each view; project and bake onto the UVs in Blender (script under `tools/blender/`).
3. Convert recolourable regions to greyscale detail maps; keep colour in fixed regions.
4. Render the stance set and compare clean vs textured at game zoom on a painted area, if one exists, in `work/review/sprite3d-sd-textures/`.

## Done when
Shots exist for the human figure and the thri-kreen, recolouring still works (scenario `tests/scenarios/pilot/sprite3d_clown.json` passes), and a short `needs-user` task asks the user to judge the look.

## Result (2026-12-12, needs-user: ComfyUI was down)
Built and checked the whole chain with a stand-in paint; the SDXL paint itself was not run, since a worker may not start ComfyUI (pitfalls.md) and `tools/art_style.py --check` said "ComfyUI not answering".
- **Views** (step 1): `tools/blender/paint_views.py -- <dir> --body mpfb|thrikreen` renders the rest-pose figure from front, back, left and right at 1024 px: 16-bit depth, view-space normals, the role ID pass, `views.json`. About 20 s a body. Output in `D:\Downloads\gemrb\dsport\work\paint\mpfb\` and `...\thrikreen\`.
- **Paint and detail** (steps 2-3): `tools/sprite3d_paint.py hints|paint|standin|detail|sheet`. `paint` queues one txt2img per view (style.json `jobs.texture.view_prompt`, union ControlNet in depth mode at 0.8, IP-Adapter on the style references). `detail` keeps only the paint's small-scale luminance per role region (divided by its own blur, sigma 24 px), so the views' painted light and colours are dropped. Every PC region is a clown role, so there is no fixed-colour region to keep colour in.
- **Projection instead of a UV bake** (a change from step 2): `render_sprites.py --paint <dir>` (off by default) projects the views at render time from stored rest-pose positions and normals, with a depth test per view, so the paint stays on the skin in every pose and no frame is baked. A UV bake was dropped because the primitive figures' UVs are per part, and the result would be the same.
- **Check with the stand-in** (step 4, six stances: stand, walk, attack, cast, hit, die; 8 directions each): painted vs clean lit frames differ by more than 8 levels in 12.3% (human) and 30.0% (thri-kreen) of opaque pixels. Two runs of the same command differ in about 0.3%. The role (`_id`) pass differs in 0.28% and 0.00%, the same as that run-to-run noise, so the clown regions are unchanged. `sprite3d_clown` passes on this branch's build (it uses the game's BAMs, which `--paint` does not touch). The gate passed for DS1 and DS2.
- Sheets in `D:\Downloads\gemrb\dsport\work\review\sprite3d-sd-textures\`: `<body>_standin_clean_paint.png` (stand and walk), `<body>_standin_stances.png` (one frame per stance), `<body>_views_standin.png` (hint, paint, detail per view). At game zoom the stand-in's mottling shows as faint patches. A 1024 px view shrinks about 12x onto an 80 px figure, so fine scuffs average away.

## Open questions (user)
1. Start ComfyUI (`run_nvidia_gpu.bat`), then either run the three commands in [sprite3d-sd-textures-run](/tasks/sprite3d-sd-textures-run.md) yourself or promote it for a worker while the server is up.
2. Then judge the look in [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md).

## User answer (2026-12-12)
ComfyUI is up (`art_style.py --check` passes); the renders go to [sprite3d-sd-textures-run](/tasks/sprite3d-sd-textures-run.md), the look to [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md).
