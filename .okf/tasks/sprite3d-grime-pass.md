---
type: task
title: 'Rendered sprites: a dirtier, grungier Athas look for every rendered figure'
description: 'The rendered figures read clean and smooth next to DS art. Once the background art is replaced too, give every figure a worn, dusty, grimy look (materials, wear, sun-bleached cloth, dirt) so the whole game feels like Athas.'
status: draft
task_state: open
priority: 8
size: M
depends_on: [/tasks/art-upscale-trial.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T14:30:00Z
---

# Rendered sprites: a dirtier, grungier look

**Opened (user, 2026-12-05):** the rendered human "stands out because not everything else is modeled in the new way. and the background pixel art will eventually get replaced, too. it will eventually need to be *dirtier* and *grungier* but that's a future improvement."

## Do
- Once the area art direction is chosen ([art-upscale-trial](/tasks/art-upscale-trial.md) and what follows), give the figures' materials wear and grime: dusty, sun-bleached cloth, scuffed leather, dirt at the feet and hands, duller metal (Athas has little metal).
- Render the human and thri-kreen and compare at game zoom against the new backgrounds.

## Done when
Shots in `work/review/sprite3d-grime-pass/` show grimy figures that sit with the new backgrounds, and a short `needs-user` task asks the user to judge them.

See also (2026-12-08): [sprite3d-sd-textures](/tasks/sprite3d-sd-textures.md), SDXL-painted textures baked onto the models, one way to get the worn look.
