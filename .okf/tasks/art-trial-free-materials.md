---
type: task
title: 'Art: trial CC0 sand, leather, bark and clay materials on the rendered figures'
description: 'Download about 6 CC0 materials from Poly Haven / ambientCG (sand, leather, bark, clay) and compare them with the procedural shaders on the pilot figure and its gear at sprite size.'
status: draft
task_state: done
verify_none: 'art trial only: standalone Blender trial and sheet scripts, nothing in the build or tests reads them'
parent: art-free-assets-downloads
priority: 7
size: S
depends_on: []
touches: [tools/blender/material_trial.py, tools/material_trial_sheet.py, .okf/reference/free-art-assets.md]
tags: [art, sprites, blender, materials]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T23:30:00Z
---

# Art: trial the CC0 materials

Approved by the user (2026-12-10) in [art-free-assets-downloads](/tasks/art-free-assets-downloads.md), item 6. Candidates: [Free 3D art assets](/reference/free-art-assets.md), "Materials".

## Do
- Download about 6 into `extract/art-free/materials/` (never committed): e.g. Poly Haven `brown_leather`, `bark_brown_02`, `clay_plaster`, `aerial_sand`; ambientCG `Leather0xx`, `Wood09x`.
- Apply them to the pilot figure's leather and wood parts and gear, render at sprite size (~100 px) beside the procedural shaders.

## Done when
A review sheet in `work/review/art-trial-free-materials/` and a `needs-user` follow-up asking the user which materials to adopt.

## Result
Done 2026-12-11. Sheet: `work/review/art-trial-free-materials/material-sheet.png` (README and frames beside it). Six CC0 1k textures (colour + roughness) in `extract/art-free/materials/`: Poly Haven `brown_leather`, `bark_brown_02`, `clay_plaster`, `aerial_sand`; ambientCG `Leather026`, `Wood092`.
- New `tools/blender/material_trial.py` builds the MPFB figure with shield and staff and re-materials its leather (belt, boots, shield) and wood (staff) per variant (flat, procedural, Poly Haven, ambientCG, mixed), box-projected on object coordinates; it renders the lit and role passes plus ground and wall swatches against `art/area3d/kit.blend`'s `mat_sand_ochre` / `mat_mudbrick`. `tools/material_trial_sheet.py` builds the sheet, with a game column per pose through `sprite3d.clown`. sprite3d.py / render_sprites.py unchanged.
- Seen: at ~100 px the grain is invisible (belt 2-3 px); through the clown palette every variant looks nearly like `flat`; `Leather026` is near black; `bark_brown_02` makes the staff grey and mottled, `Wood092` clean orange-brown; `aerial_sand` is pale grey (needs an ochre tint), `clay_plaster` a flat brown slab beside the kit's mudbrick courses.
- Follow-up (needs-user): [art-free-materials-adopt](/tasks/art-free-materials-adopt.md).
