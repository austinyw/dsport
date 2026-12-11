---
type: task
title: 'Art: rebuild the area tiles with the chosen upscaler'
description: 'Apply the upscaler the user picks in art-upscale-trial to every DS1 and DS2 areas tiles in Stage A.'
status: draft
task_state: rejected
priority: 7
size: M
depends_on: [/tasks/art-upscale-trial.md, /tasks/art-upscale-choice.md, /tasks/art-painted-reimagine.md]
touches: [tools, tools/build_game.py]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Art: rebuild the area tiles with the chosen upscaler

**Opened (user, 2026-12-05):** split from the epic [phase-6-art](/tasks/phase-6-art.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Context
Today's art is DS's own, upscaled 3x nearest-neighbour as a placeholder; options and their install cost: [Art tools](/ideas/art-tools.md). Only Pillow and numpy are installed: anything else needs the user's OK first.

**From art-upscale-choice (2026-12-11):** areas keep nearest-neighbour for now (`art/style.json` `upscale.areas`): DS's dithered textures barely change under any scaler or ESRGAN, and SDXL at 0.3 changes little. This task now waits for [art-painted-reimagine](/tasks/art-painted-reimagine.md) and becomes "build the areas from the painted outputs".

## Do
- Add the chosen method to the Stage A art step, keep nearest-neighbour as a fallback option, and rebuild.
- Shots of a few areas (or the party picker and an inventory) before and after.

## Done when
The build uses the chosen method, the shots are recorded, and all scenarios pass.

## Rejected (user, 2026-12-11)
After the upscale sheets (art-upscale-trial, art-upscale-choice) the user found every upscaled and repainted result poor ("they all look pretty bad") and chose to rebuild the art in 3D with Blender. Areas are rebuilt in 3D instead ([area3d-pilot](/tasks/area3d-pilot.md), [area3d-from-layout](/tasks/area3d-from-layout.md)).
