---
type: task
title: 'Art: pick which CC0 materials (if any) replace the procedural leather, wood, sand and clay'
description: 'User picks from the art-trial-free-materials sheet: keep flat/procedural, or adopt Poly Haven brown_leather / bark_brown_02 / aerial_sand / clay_plaster or ambientCG Leather026 / Wood092 for figure leather, gear wood, area sand and walls; then the picks go into render_sprites.py / area_kit.py with the texture files and licence noted.'
status: draft
task_state: done
parent: art-trial-free-materials
priority: 7
size: S
depends_on: []
touches: [tools/blender/render_sprites.py, tools/blender/area_kit.py, .okf/reference/free-art-assets.md]
tags: [art, sprites, blender, materials, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T20:00:00Z
---

# Art: adopt CC0 materials?

Follow-up of [art-trial-free-materials](/tasks/art-trial-free-materials.md). Sheet: `work/review/art-trial-free-materials/material-sheet.png` (README beside it). Licences: [Free 3D art assets](/reference/free-art-assets.md), "Materials".

## Questions for the user
1. Figure leather (belt, boots, shield): keep the flat colour, or use `brown_leather` / `Leather026` / the procedural noise leather? (The game columns show the clown palette erases nearly all the difference: the CRE colour replaces the hue.)
2. Gear wood (staff, hafts, bow): flat, procedural wave, `Wood092` or `bark_brown_02`?
3. Area sand and walls: keep the kit's procedural `mat_sand_ochre` / `mat_mudbrick`, or try `aerial_sand` (needs an ochre tint) / `clay_plaster` in [area3d-pilot](/tasks/area3d-pilot.md)?

## Recommendation (FYI)
Keep the procedural/flat materials for figures and gear (no visible gain at ~100 px through the clown palette, and committing image files adds licence bookkeeping and repo size); if any, `Wood092` for gear wood. For areas, the textures may matter more at full area scale with lighting; judge in area3d-pilot rather than here.

## Worker note (2026-12-12)
Claimed by an unattended worker after the 2026-12-11 bulk promotion, but questions 1-3 above still have no answers in this file, so nothing was wired in. The sheet is still at `work/review/art-trial-free-materials/material-sheet.png` in the main checkout. To unblock: write the picks under each question (or "keep all procedural", which closes this task with no code change) and set `task_state: open`.

## Do (after the answers)
- Copy the picked 1k textures into the repo (e.g. `art/materials/`, with a CC0 note per file) and wire them into `render_sprites.py` (`material()` / `WOOD`) or `area_kit.py`, box-projected as in `tools/blender/material_trial.py` `image_mat`.
- Re-render the pilot and check the sprite3d contact sheet.

## Decision (user, 2026-12-12)
Keep all procedural: figure leather, gear wood, and area sand and walls stay on the procedural / flat materials. No textures are copied in, no code change.
