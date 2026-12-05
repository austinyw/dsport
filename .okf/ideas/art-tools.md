---
type: idea
title: 'Tools for basic art from DS1'
description: 'Which tools exist to make basic art from DS1, and does anything need installing? Answered; the choice waits for Phase 6.'
status: draft
idea_state: needs-user
tasks: [/tasks/phase-6-art.md]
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
