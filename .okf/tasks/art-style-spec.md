---
type: task
title: 'Art: one style spec shared by painted areas and rendered figures'
description: 'Write down the settings both art pipelines must share (light direction, camera, palette notes, style reference set, prompt, seed, sampler, later a style LoRA) in one file that the area painting, concept sheets and texture jobs read.'
status: draft
task_state: done
priority: 8
size: S
depends_on: [/tasks/art-painted-comfyui-install.md]
touches: [art/style.json, tools/art_style.py, tools/art_refs.py, .okf/ideas/art-tools.md]
verify_none: 'art tooling outside the build: no build input, tests or run tool changed (receipt.in_scope is False for every file); proven by two live ComfyUI trials'
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Art: one style spec shared by painted areas and rendered figures

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

## Why
The user chose the local ComfyUI route for consistency. Painted areas and rendered figures only look like one game if they share light, perspective and style.

## Do
- Light from the upper left, as the figure renders; the camera angle and px/m from `tools/blender/render_sprites.py` (signed off in [sprite3d-camera-signoff](/tasks/sprite3d-camera-signoff.md)); areas keep DS's own perspective.
- The style reference set: paths of a few BG1/BG2/IWD/PST area screenshots on this PC (references only, never copied into the repo or shipped), the base model, ControlNet and IP-Adapter weights, prompt, negative prompt, seed, sampler, steps, denoise.
- Put it in `tools/art_style.json`, read by the ComfyUI batch script of [art-painted-reimagine](/tasks/art-painted-reimagine.md), [art-concept-sheets](/tasks/art-concept-sheets.md) and [sprite3d-sd-textures](/tasks/sprite3d-sd-textures.md).
- Later, after the user approves samples: a style LoRA trained on our own approved outputs only, added to the spec.

## Done when
The spec file exists, the first trial (area or concept sheet) reads it, and [Art tools](/ideas/art-tools.md) links it.

## Result (2026-12-11)
Done: `art/style.json` (light, camera, Athas palette, 5 BG1/BG2/IWD/PST style references, models, prompt, seed 18071995, dpmpp_2m karras 30 steps, per-job overrides for area, concept and texture), `tools/art_style.py` (`job()`, `--check`, graph builder, `--trial` over ComfyUI's HTTP API) and `tools/art_refs.py` (reads KEY/BIF/WED/TIS and crops the references into `D:\Downloads\gemrb\art-refs\`, outside the repo). `--check` passes; an area trial (D1RG02 crop, 47 s) and a concept trial (11 s) both ran from the spec. The installed ControlNet union model has no tile mode, so area jobs use Canny edges (ProMax would add tile). The spec lives in `art/`, not `tools/` (where every non-.py file counts as a build input, so each style tweak would have asked for a game build and suite gate). [Art tools](/ideas/art-tools.md) links it.
