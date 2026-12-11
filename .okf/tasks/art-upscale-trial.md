---
type: task
title: 'Art: compare upscalers on a sample of portraits, tiles and icons'
description: 'Render the same sample (portraits, one areas tiles, item icons, a UI panel) with the current 3x nearest-neighbour and with better scalers, side by side, so the user can pick the method for the rest of the art.'
status: draft
task_state: open
priority: 6
size: M
depends_on: []
touches: [tools/art_upscale.py, .okf/ideas/art-tools.md, .okf/tasks/art-upscale-choice.md]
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
