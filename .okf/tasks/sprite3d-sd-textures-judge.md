---
type: task
title: 'Rendered sprites: judge the worn look (grime pass and SDXL-painted figures) and pick what to ship'
description: 'Look at the grime sheets (grime 0, 0.5, 1) and the clean vs SDXL-painted sheets (human, thri-kreen) on the 3D-rebuilt D1RG02, and say which worn look (grime level, painted, both or neither) the figures ship with; was also sprite3d-grime-choice.'
status: draft
task_state: done
priority: 7
size: S
parent: sprite3d-sd-textures
depends_on: [/tasks/sprite3d-sd-textures-run.md]
touches: []
tags: [art, sprites, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Rendered sprites: judge the SDXL-painted figures

## For the user
One decision on the figures' worn look (user, 2026-12-12: the grime choice, sprite3d-grime-choice, folded in here). It waits for [sprite3d-sd-textures-run](/tasks/sprite3d-sd-textures-run.md), so both looks can be compared at once.

**Grime sheets** (ready now) in `D:\Downloads\gemrb\dsport\work\review\sprite3d-grime-pass\`, shown at 2x, each figure on the 3D-rebuilt D1RG02 at the party's entry point (3016, 2502), at the game's own scale, clowned as the BAM build does:
- `human_grime_0_0.5_1.png`: the MPFB human, rows grime 0 (today), 0.5 and 1; columns stand S, SW, E and walk SE.
- `thrikreen_grime_0_0.5_1.png`: the thri-kreen, the same rows and columns.

What `render_sprites.py --grime G` does: an even film of dust, sun bleach on faces turned up (crown, shoulders), dust patches and scuffs (two noise scales), dirt up to 0.4 m and round the hands, duller and rougher metal. In game only each role's light and dark survives: the CRE palette sets the hue, and `sprite3d.clown` stretches each role over its own range, which erases the even dust film. At G 1: mottled tunic and trousers, darker boots and shins, a dustier crown. At 0.5 it is hard to see. Today the default is 0, so nothing in the game has changed.

**Painted sheets** (ready, 2026-12-12, from [sprite3d-sd-textures-run](/tasks/sprite3d-sd-textures-run.md)) in `D:\Downloads\gemrb\dsport\work\review\sprite3d-sd-textures\`, same place, scale and clowning as the grime sheets (`<body>` = `human` or `thrikreen`):
- `<body>_clean_standin_sdxl.png`: rows clean, stand-in paint (noise), SDXL paint; columns stand S, SW, E and walk SE.
- `<body>_sdxl_stances.png`: rows clean and SDXL; one frame each of stand, walk, attack, cast, hit and die.
- `<body>_views_sdxl.png`: what SDXL painted, per view (front, back, left, right): depth hint, paint, detail map. Props SDXL adds outside the figure (a plant, wings) are dropped. The views disagree on clothing (SDXL paints each one on its own); only the brightness per role region is kept.
- Measured: SDXL paint changes 15.7% (human) and 23.2% (thri-kreen) of the figure's lit pixels by more than 8 levels; the role regions are unchanged.

Questions:
1. Grime: is G 1 right, too weak, or too strong? If too weak, the next step is more contrast in the patches; past that, painted textures or darker CRE colours, since the clown stretch caps what shading alone can do.
2. Painted: does the wear read at game zoom, or does it blur away (a figure is about 80 px tall, so a 1024 px painted view shrinks about 12x)? If it reads but is weak: a smaller `--sigma` in `sprite3d_paint.py detail`, or a wider clamp than 0.5-1.5?
3. Which ships: a grime level, painted, both, or neither? (If a grime level: it becomes the `--grime` default.)

## Done when
The user has answered; a follow-up task ships the choice (re-render the figures' BAMs with it, the sprite3d pilot scenarios).

## Result (user, 2026-12-15)
Grime 0.5 ships; the SDXL-painted look does not. Shipped by [sprite3d-grime-default](/tasks/sprite3d-grime-default.md); [sprite3d-sd-textures-consistent-views](/tasks/sprite3d-sd-textures-consistent-views.md), only worth doing for the painted look, is rejected.
