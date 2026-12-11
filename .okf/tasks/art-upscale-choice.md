---
type: task
title: 'Art: pick the upscaler for portraits, icons, UI and area tiles'
description: 'Look at the side-by-side sheets from art-upscale-trial and pick the scaling method per art group (or approve a download to try more), so the rescale tasks can run.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/art-upscale-trial.md]
touches: [.okf/ideas/art-tools.md, art/style.json, tools/art_style.py, tools/art_upscale.py, .okf/tasks/art-areas-rescale.md, .okf/tasks/art-portraits-icons-rescale.md]
verify_none: 'art tooling and docs outside the build (no build input, test or run tool); proven by the regenerated sheets and art_style.py --check'
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art: pick the upscaler for portraits, icons, UI and area tiles

**Opened (agent, 2026-12-11):** filed by [art-upscale-trial](/tasks/art-upscale-trial.md), as its "Do" asks.

## Sheets
Made by `tools/art_upscale.py --sdxl` into the main checkout's `build/` (regenerate with the same command; the SDXL column needs the ComfyUI server):
- `D:\Downloads\gemrb\dsport\build\art-trial\portraits.png`: 6 PORT faces (32 px)
- `D:\Downloads\gemrb\dsport\build\art-trial\icons.png`: 6 slot icons (18 px) and 4 scenery object sprites
- `D:\Downloads\gemrb\dsport\build\art-trial\ui_panel.png`: the pouch and chest panels (90x125)
- `D:\Downloads\gemrb\dsport\build\art-trial\area_tiles.png`: a 336 px native crop of D1RG02

Columns: nearest (today), bicubic, lanczos, scale3x (AdvMAME3x), scale3x+s (Scale3x then a light smooth), and for the area SDXL through `art/style.json`'s `area` job at denoise 0.3. Small art is shown at 2x of the 3x result.

## What the agent sees (FYI)
- **Icons and UI:** scale3x is the clear winner on line art (the bow, quiver and hand icons get clean round strokes; bicubic and lanczos blur them, nearest stays blocky).
- **Portraits:** scale3x turns faces into flat posterised patches; bicubic/lanczos look like a soft, blurry photo; scale3x+s is the best compromise of the free methods but still reads as upscaled pixel art.
- **Area tiles:** the textures are dithered noise, so every free method looks close to nearest; SDXL at 0.3 softens the noise and keeps the layout exactly, but changes little. Real gains on areas come from [art-painted-reimagine](/tasks/art-painted-reimagine.md), not from a scaler.

## Needs your input
1. Pick a method per group (e.g. scale3x for icons and UI, scale3x+s for portraits, nearest or SDXL for areas until the painted route lands), or
2. Approve a download to try more (each then gets a column in the sheets):
   - an ESRGAN-family model for ComfyUI (Real-ESRGAN x4plus, or 4x-UltraSharp / an anime/pixel-art model; about 17-67 MB each, a `.pth` into `ComfyUI\models\upscale_models\`; ComfyUI's built-in UpscaleModelLoader / ImageUpscaleWithModel nodes run it, no new software). The most likely gain for portraits.
   - xBRZ (the `xbrz.py` PyPI package into `.venv`, small, CPU only): a stronger pixel-art scaler than Scale3x, for icons and UI.

## Done when
The user has picked a method per group (written here and in [Art tools](/ideas/art-tools.md)), or the approved downloads have been tried and a pick made; then [art-areas-rescale](/tasks/art-areas-rescale.md) and [art-portraits-icons-rescale](/tasks/art-portraits-icons-rescale.md) can start.

## Result (2026-12-11)
User: "do both for different types". Installed xBRZ (`xbrz.py` into `.venv` from its GitHub source, commit 0352a87: the PyPI sdist lacks `xbrz.h` and has no cp313 wheel; built with VS Build Tools 2022) and the official Real-ESRGAN x4plus and x4plus_anime_6B models (BSD-3, 64 and 17 MB) into ComfyUI's `models/upscale_models/`. `tools/art_upscale.py --esrgan --sdxl` regenerated all four sheets with 8-9 methods. Picks, in `art/style.json` `upscale`: xBRZ for icons, UI and sprites (ESRGAN turned the hand icon into bars and smears sprite edges); Real-ESRGAN x4plus for portraits, reviewed one by one (it reads as painted but reinterprets some faces); areas stay nearest until the painted route. `art_style.py --check` now checks both. ComfyUI quirk: loading the SDXL checkpoint after ESRGAN jobs failed twice ('HostBuffer.read_file_slice failed'), so the sheet script runs SDXL first. art-areas-rescale now also waits on art-painted-reimagine.
