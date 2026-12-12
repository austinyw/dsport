---
type: task
title: 'Rendered sprites: judge the grime pass and pick a level'
description: 'Look at the grime sheets (human and thri-kreen at grime 0, 0.5 and 1 on the 3D-rebuilt D1RG02) and say whether the worn look is right, which level to ship, or what to change.'
status: draft
task_state: rejected
priority: 8
size: S
parent: sprite3d-grime-pass
depends_on: [/tasks/sprite3d-grime-pass.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Rendered sprites: judge the grime pass

**Opened (agent, 2026-12-12):** filed by [sprite3d-grime-pass](/tasks/sprite3d-grime-pass.md), as its "Done when" asks.

## Sheets
In `D:\Downloads\gemrb\dsport\work\review\sprite3d-grime-pass\`, shown at 2x. Each figure stands on the 3D-rebuilt D1RG02 at the party's entry point (3016, 2502), at the game's own scale, clowned as the BAM build does:
- `human_grime_0_0.5_1.png`: the MPFB human, rows grime 0 (today), 0.5 and 1; columns stand S, SW, E and walk SE.
- `thrikreen_grime_0_0.5_1.png`: the thri-kreen, the same rows and columns.

What `--grime G` does: an even film of dust, sun bleach on faces turned up (crown, shoulders), dust patches and scuffs (two noise scales), dirt up to 0.4 m and round the hands, duller and rougher metal. In game only each role's light and dark survives: the CRE palette sets the hue, and `sprite3d.clown` stretches each role over its own range, which erases the even dust film. What shows at G 1: mottled tunic and trousers, darker boots and shins, a dustier crown. At 0.5 it is hard to see.

## Questions
1. Is the look at G 1 right, too weak, or too strong? If too weak, the next step up is more contrast in the patches. Past that, painted textures ([sprite3d-sd-textures](/tasks/sprite3d-sd-textures.md)) or darker CRE colours, since the clown stretch caps what shading alone can do.
2. If it is right, which level becomes the default? Then the game's figures get re-rendered with it (the sprite3d pilot scenarios). Today the default is 0, so nothing in the game has changed.

## Rejected (user, 2026-12-12)
Combined into [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md): the worn-look decision (grime level and SDXL-painted figures) is asked once there, with these sheets and questions.
