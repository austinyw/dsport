---
type: task
title: 'Rendered sprites: a dirtier, grungier Athas look for every rendered figure'
description: 'The rendered figures read clean and smooth next to DS art. Once the background art is replaced too, give every figure a worn, dusty, grimy look (materials, wear, sun-bleached cloth, dirt) so the whole game feels like Athas.'
status: draft
task_state: done
priority: 8
size: M
depends_on: [/tasks/art-upscale-trial.md]
touches: [tools/blender/render_sprites.py, tools/grime_review.py, .okf/project/pitfalls.md]
verify_none: 'render_sprites.py is not run by the build or --all (the sprite3d pilot scenarios need its BAMs rendered by hand), and --grime defaults to 0, which builds no new nodes or attributes: default stand+walk MPFB frames from main and from this branch differ in 0.31% of opaque pixels by more than 8 levels, less than two runs of the branch itself (0.34%, EEVEE run-to-run noise, see pitfalls.md); grime 0.5/1 renders and review sheets in work/review/sprite3d-grime-pass'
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

## Result (2026-12-12)
Done: the area direction became 3D-rebuilt areas ([area3d-pilot](/tasks/area3d-pilot.md), D1RG02 patched), so figures are compared on that area. `render_sprites.py --grime G` (default 0, so it changes nothing by default) adds to every lit material an even dust film, sun bleach on faces turned up, dust patches and scuffs (noise on a `rest` position attribute, so the pattern stays put while the rig moves), dirt at the feet, shins and hands (a `grime` vertex attribute), and duller metal. `tools/grime_review.py` clowns the frames as the BAM build does and stands them on an area crop at game scale. In game only luminance survives the clown palette's per-role stretch. Grime 0.6 in the first, gentler version was almost invisible, so the patches, scuffs and dirt were made stronger. At G 1 the tunic and trousers are mottled, the boots and shins darker and the crown dusty; at 0.5 the effect is faint. Sheets: `work/review/sprite3d-grime-pass/` (human and thri-kreen, G 0/0.5/1). The level is for the user to judge in needs-user [sprite3d-grime-choice](/tasks/sprite3d-grime-choice.md). Not shown: gear (the duller metal), since the sheet tool draws bodies only.

See also (2026-12-08): [sprite3d-sd-textures](/tasks/sprite3d-sd-textures.md), SDXL-painted textures baked onto the models, one way to get the worn look.
