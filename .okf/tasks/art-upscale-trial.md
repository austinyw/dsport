---
type: task
title: 'Art: compare upscalers on a sample of portraits, tiles and icons'
description: 'Render the same sample (portraits, one areas tiles, item icons, a UI panel) with the current 3x nearest-neighbour and with better scalers, side by side, so the user can pick the method for the rest of the art.'
status: draft
task_state: done
priority: 6
size: M
depends_on: []
touches: [tools/art_upscale.py, .okf/ideas/art-tools.md, .okf/tasks/art-upscale-choice.md, .okf/tasks/art-areas-rescale.md, .okf/tasks/art-portraits-icons-rescale.md]
verify_none: 'dev art tool outside the build (no build input, test or run tool); proven by the sheets it wrote'
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Art: compare upscalers on a sample of portraits, tiles and icons

**Opened (user, 2026-12-05):** split from the epic [phase-6-art](/tasks/phase-6-art.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Context
Today's art is DS's own, upscaled 3x nearest-neighbour as a placeholder; options and their install cost: [Art tools](/ideas/art-tools.md). Only Pillow and numpy are installed: anything else needs the user's OK first.

## Do
- Methods that need nothing new (Pillow/numpy: e.g. an xBR/EPX-style scaler written in numpy) can be tried directly. For methods that need an install (xBRZ/hqx packages, Real-ESRGAN), list size and requirements and ask in a `needs-user` task before installing.
- Write side-by-side sheets to `build/art-trial/` and file a short `needs-user` task `art-upscale-choice` with their paths; this task ends `done`.

## Done when
The sheets exist for every method tried, and the choice task is filed.

## Result (2026-12-11)
Done: `tools/art_upscale.py` scales native DS1 portraits, slot icons, scenery sprites, two UI panels and a D1RG02 crop 3x with nearest, bicubic, lanczos, scale3x (AdvMAME3x, numpy) and scale3x+smooth, plus SDXL through `art/style.json` for the area (`--sdxl`, ComfyUI); four sheets in the main checkout's `build/art-trial/`. Scale3x wins on icons and UI line art; no free method does well on portraits; areas barely change with any scaler. Filed `needs-user` [art-upscale-choice](/tasks/art-upscale-choice.md) (pick per group, or approve an ESRGAN model / xBRZ to try), and the two rescale tasks now wait on it.
