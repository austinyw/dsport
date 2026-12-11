---
type: task
title: 'Art: reimagine the pixel art at painted quality, in the style of BG1/BG2/IWD/PST'
description: 'Go beyond upscaling: redo the DS1/DS2 pixel art (areas, portraits, icons, UI) at the painted quality of the Infinity Engine games, using BG1, BG2, IWD and Planescape: Torment art as the style reference.'
status: draft
task_state: rejected
priority: 9
size: L
depends_on: [/tasks/art-painted-comfyui-install.md]
touches: [tools, .okf/ideas/art-tools.md]
tags: [art, release]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T12:00:00Z
---

# Art: reimagine the pixel art at painted quality

**Opened (user, 2026-12-07):** low priority (P9); the reference is the art of BG1, BG2, IWD and PST (Planescape: Torment).

## Context
- Today's art is DS's own, upscaled 3x nearest-neighbour as a placeholder. [art-upscale-trial](/tasks/art-upscale-trial.md) compares upscalers; [art-areas-rescale](/tasks/art-areas-rescale.md) and [art-portraits-icons-rescale](/tasks/art-portraits-icons-rescale.md) apply the chosen one. This task goes further: new painted-quality art that keeps DS's content and layout. Options and install costs: [Art tools](/ideas/art-tools.md).
- The Infinity Engine games' art is the style reference only (palette, lighting, level of detail, painted pre-rendered look). None of their art goes into the port's files.
- Method chosen (user, 2026-12-08, for consistency): local ComfyUI + SDXL img2img with ControlNet and IP-Adapter, not a cloud image editor; the install waits for [art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md), which also holds the method details.

## Do
1. Pick reference sheets from the installed games (areas, portraits, icons, UI) to define the target style.
2. Trial on a small sample (one area, a few portraits and icons), keeping each area's walkable layout, doors and hotspots exactly where they are. Write side-by-side sheets (DS original, current upscale, reimagined, reference) to `build/art-painted/`.
3. File a `needs-user` task with the sheets and the method's cost for the user to approve before doing all the art.

**From art-style-spec (2026-12-11):** start from `tools/art_style.py --trial area <area png> --crop X,Y,W,H` (the spec's `area` job). One 1024 px crop of D1RG02 at denoise 0.4 took 47 s: the layout held exactly, but the change is mild (pixel noise softened, little paint), so raise denoise and the IP-Adapter weight from there. ControlNet tile mode needs the ProMax union file (~2.5 GB, the user's download); the installed model only does Canny/lineart, which is what the spec uses now.

## Done when
The sample sheets exist and the user approved a method (or rejected the idea); follow-up tasks for the full art set are filed.

## Rejected (user, 2026-12-11)
After the upscale sheets (art-upscale-trial, art-upscale-choice) the user found every upscaled and repainted result poor ("they all look pretty bad") and chose to rebuild the art in 3D with Blender. Areas are rebuilt in 3D instead ([area3d-pilot](/tasks/area3d-pilot.md)); SDXL stays for concept sheets and textures only.
