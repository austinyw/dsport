---
type: idea
title: 'Tools for basic art from DS1'
description: 'Which tools exist to make basic art from DS1, and does anything need installing? Answered; the choice waits for Phase 6.'
status: draft
idea_state: needs-user
tasks: [/tasks/phase-6-art.md, /tasks/art-painted-comfyui-install.md, /tasks/art-style-spec.md, /tasks/sprite3d-kiln-install.md]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Tools for basic art from DS1

Question from the user: which tools exist to create basic art models from DS1; is anything to install?

Answer (2026-11-24): today the port uses only Python with Pillow and numpy (in `.venv`): DS sprites and tiles are decoded (`tools/dsimg.py`) and upscaled 3x nearest-neighbour; nothing else is installed. Options, each needing the user's OK before installing: pixel-art scalers (xBRZ/hqx, small Python packages, CPU only); AI upscalers (Real-ESRGAN and similar: a large download, best with a GPU); 3D or paint tools (Blender, Aseprite) only if new art is drawn by hand. Decide when Phase 6 starts.

## Tasks
- [Phase 6: new art](/tasks/phase-6-art.md)
- [art-upscale-trial](/tasks/art-upscale-trial.md)
- [art-areas-rescale](/tasks/art-areas-rescale.md)
- [art-portraits-icons-rescale](/tasks/art-portraits-icons-rescale.md)

## Painted art and image-to-model (user, 2026-12-08)
Local ComfyUI + SDXL img2img (ControlNet, IP-Adapter) for painted areas, chosen for consistency over cloud editors; the user installs it. The same install serves the figures: concept sheets, image-to-3D meshes and painted textures; blender-kiln is trialled as a second image-to-model route.
- [art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md), [art-style-spec](/tasks/art-style-spec.md), [art-concept-sheets](/tasks/art-concept-sheets.md)
- [sprite3d-kiln-install](/tasks/sprite3d-kiln-install.md), [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md), [sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md), [sprite3d-sd-textures](/tasks/sprite3d-sd-textures.md)
- Ready-made instead: [art-free-assets-survey](/tasks/art-free-assets-survey.md), free models, rigs and animations (itch.io and others) and their licences; may make the routes above unnecessary.

## Free assets (survey, 2026-12-10)
[Free 3D art assets](/reference/free-art-assets.md). Short answer: free CC0 assets can replace most **animation** (KayKit Character Animations, Quaternius UAL, CMU/100STYLE mocap, retargeted onto MPFB) and the **shapes of most gear** (KayKit, Quaternius weapons), and give CC0 **materials**. They do not replace the **human bodies** (MPFB stays, also CC0) or the **thri-kreen** (no free four-armed mantis man exists; it stays our own model). NC and QAL sources are excluded or need the author's word, since the BAMs ship under CC BY-SA 4.0. Downloads to approve: [art-free-assets-downloads](/tasks/art-free-assets-downloads.md).
