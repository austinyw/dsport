---
type: task
title: 'Art: rebuild portraits and item icons with the chosen upscaler'
description: 'Apply the chosen upscaler to every portrait (DS1 and DS2 sets) and item icon in Stage A.'
status: draft
task_state: rejected
priority: 7
size: M
depends_on: [/tasks/art-upscale-trial.md, /tasks/art-upscale-choice.md]
touches: [tools, tools/build_game.py]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Art: rebuild portraits and item icons with the chosen upscaler

**Opened (user, 2026-12-05):** split from the epic [phase-6-art](/tasks/phase-6-art.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Context
Today's art is DS's own, upscaled 3x nearest-neighbour as a placeholder; options and their install cost: [Art tools](/ideas/art-tools.md). Only Pillow and numpy are installed: anything else needs the user's OK first.

**From art-upscale-choice (2026-12-11):** methods are in `art/style.json` `upscale`: xBRZ for icons, UI and sprites (the `xbrz.py` package in `.venv`, CPU, alpha-aware), Real-ESRGAN x4plus for portraits (through ComfyUI, `art_style.upscale()`, 4x then Lanczos to 3x). A build must not need ComfyUI or a GPU: generate the ESRGAN portraits once with a tool and commit them (like the committed-BAM route of sprite3d-build-route), review each one (ESRGAN reinterprets some faces: PORT 1 got an open grin, PORT 3 nearly lost its eyes) and fall back to xBRZ for a bad one. xBRZ can run in Stage A if `.venv` setup installs it (see portable-python-env).

## Do
- Add the chosen method to the Stage A art step, keep nearest-neighbour as a fallback option, and rebuild.
- Shots of a few areas (or the party picker and an inventory) before and after.

## Done when
The build uses the chosen method, the shots are recorded, and all scenarios pass.

## Rejected (user, 2026-12-11)
After the upscale sheets (art-upscale-trial, art-upscale-choice) the user found every upscaled and repainted result poor ("they all look pretty bad") and chose to rebuild the art in 3D with Blender. Portraits and icons are rendered in 3D instead ([portraits3d](/tasks/portraits3d.md), [items3d-icons](/tasks/items3d-icons.md)); the UI question is [ui-art-route](/tasks/ui-art-route.md).
