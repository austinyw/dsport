---
type: task
title: 'Art: rebuild portraits and item icons with the chosen upscaler'
description: 'Apply the chosen upscaler to every portrait (DS1 and DS2 sets) and item icon in Stage A.'
status: draft
task_state: open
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

## Do
- Add the chosen method to the Stage A art step, keep nearest-neighbour as a fallback option, and rebuild.
- Shots of a few areas (or the party picker and an inventory) before and after.

## Done when
The build uses the chosen method, the shots are recorded, and all scenarios pass.
