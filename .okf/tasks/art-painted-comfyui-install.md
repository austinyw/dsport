---
type: task
title: 'Art: user installs ComfyUI + SDXL locally for the painted-area trial'
description: 'The user installs ComfyUI portable with SDXL, ControlNet (Tile, Depth/Lineart) and IP-Adapter (about 12 GB, under D:\Downloads\gemrb\) as the img2img method that repaints extracted DS area BMPs in the painted Infinity Engine style.'
status: draft
task_state: needs-user
priority: 9
size: S
depends_on: []
touches: [.okf/ideas/art-tools.md]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T12:00:00Z
---

# Art: user installs ComfyUI + SDXL locally for the painted-area trial

**Opened (user, 2026-12-08):** the user picked the local ComfyUI route for [art-painted-reimagine](/tasks/art-painted-reimagine.md), for consistency across areas. Cloud image editors (Nano Banana 3, Flux Kontext, GPT-image) were turned down: results drift between calls and there is no hard layout lock.

## For the user (user installs, 2026-12-08)
The user installs these themselves (under `D:\Downloads\gemrb\`, outside the repo, not shipped) and reports the ComfyUI folder, its port, and the model file names, then sets this task `done`:
- ComfyUI portable (~2 GB; GPL-3.0; local server, browser UI, JSON workflows, HTTP API for batch runs). The RTX 5070 Ti (16 GB, Blackwell) needs a CUDA 12.8+ PyTorch build, which the current portable build ships.
- SDXL base (~7 GB; CreativeML OpenRAIL++, outputs usable).
- ControlNet Tile + Depth or Lineart for SDXL, IP-Adapter for SDXL, Ultimate SD Upscale or Tiled Diffusion custom nodes (~3-5 GB).
- Optional later: Flux.1-dev fp8/GGUF (12-24 GB) if SDXL looks too much like a filter.
- Optional, shared with the Blender figures: an image-to-3D node pack (TRELLIS, MIT; or Hunyuan3D 2.x, check its regional licence terms) to turn our own SDXL concept images into base meshes for Blender (thri-kreen, gear). Not needed for the area trial.

## Method (to trial once installed)
- img2img at denoise ~0.3-0.5. ControlNet Tile holds the composition; Depth or Lineart holds walls and edges. IP-Adapter takes a few BG1/BG2/IWD/PST area screenshots as the style reference at run time. None of their art goes into the port's files.
- Large areas are painted in overlapping pieces (Ultimate SD Upscale / Tiled Diffusion) so there are no seams. Upscale to the target size first, then repaint.
- Consistency: one fixed prompt, seed, sampler settings and style reference set for every area; a LoRA trained on our own approved samples if more is needed.
- Layout check: compare edge maps of the original and the painted area, weighted on walkable-region edges from the search map; flag any area over a threshold.
- Doors and animated tiles: paint the open/closed door states and water frames together (or paint once and mask), so they match.
- Light maps and height maps are still derived from the originals, not the painted images.
- Batch: export the approved graph as workflow JSON; a `tools/` script sends each area to ComfyUI's local HTTP API. Outputs are committed or shipped as an optional art pack (players never run diffusion).

## Done when
The user installed it and gave the paths (then [art-painted-reimagine](/tasks/art-painted-reimagine.md) runs the one-area trial with this method), or dropped the idea (then that task is rejected or rethought).
