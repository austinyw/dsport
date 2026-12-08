---
type: task
title: 'Art: our own concept sheets for figures and gear with SDXL'
description: 'Generate front, side and back concept sheets in the shared art style for the thri-kreen, a few gear items and one DS1 NPC, so 3D modelling and image-to-3D have references we may use freely.'
status: draft
task_state: open
priority: 8
size: M
depends_on: [/tasks/art-painted-comfyui-install.md, /tasks/art-style-spec.md]
touches: [work/review]
tags: [art, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Art: our own concept sheets for figures and gear with SDXL

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

## Why
The thri-kreen references are commercial miniature photos: anatomy and colour only. Concept sheets we generate ourselves can be traced, measured and fed to image-to-3D ([sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md), [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md)).

## Do
- In ComfyUI with SDXL and the settings of [art-style-spec](/tasks/art-style-spec.md): front, side and back views on a plain background, same pose (A-pose for bodies), neutral light, for the thri-kreen, a DS1 templar guard, a bone shield, an obsidian-edged weapon.
- Keep the DS1 sprite and box-art traits (silhouette, colours) as the brief; no IE game art in the inputs.
- Save the sheets and the exact workflow JSON (prompt, seed, models) to `work/review/art-concept-sheets/`.

## Done when
The sheets and workflows exist, and a short `needs-user` task asks the user to pick or reject each.
