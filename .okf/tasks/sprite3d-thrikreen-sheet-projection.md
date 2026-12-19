---
type: task
title: 'Rendered sprites: kiln 2 thri-kreen painted from the sheet''s views'
description: 'Project the stocky sheet''s front, side and back views onto kiln 2''s UV-unwrapped mesh, blended by facing, so the game sprite carries the painting''s light and dark pattern; for a recoloured PC only luminance survives, so judge the luminance pattern at game size.'
status: draft
task_state: open
parent: sprite3d-kiln-sheet-fidelity
priority: 5
size: M
depends_on: [/tasks/sprite3d-thrikreen-silhouette.md]
touches: [tools/blender/kiln_sheet.py]
tags: [art, sprites, blender]
verify_none: 'art: figure texture, judged on review sheets'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T00:30:00Z
---

# Rendered sprites: kiln 2 thri-kreen painted from the sheet's views

**Opened (user, 2026-12-19).** BG2's figures (`work/review/ie-sprite-scale/ie_vs_ours_x3_tight.png`) get their detail from texture noise, strong light and dark contrast, hard edges and a cast shadow, not geometry: at 61-88 px their models are a handful of blocky shapes. Our thri-kreen draws at 89 px, smooth, evenly lit, soft-edged and shadowless. The user keeps kiln 2 (the sheet-built thri-kreen, [sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md)) and asked for these steps in order: game view, lighting and shadow, seams and noise, silhouette, sheet projection.

## Why
The painted sheet already holds the detail BG2 gets from textures: plate seams, highlights, mottling. Projected onto the mesh it is free texture detail. kiln 2's outline overlaps the sheet at IoU 0.68-0.77 ([sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md)), so edges will smear; the silhouette task comes first since a reshape after projection would redo it. Local only: no image service (route choice answer 4).

## Do
1. UV-unwrap the skin and rigid parts (kiln's `uv_check.py` for collapsed UVs).
2. Camera projection from the sheet's cut-out views (`work/review/sprite3d-image-to-mesh-trellis-run/stocky_{front,left,back}.png`), the same scale and joints as kiln_sheet.py's P(); each face takes the view it faces most, blended at the seams; bake to one texture per material.
3. Remove the painting's own lighting where it fights the render's (keep the local contrast, flatten the large gradient), so the render's light still reads.
4. Judge through `sprite3d.py preview`: luminance only on the recoloured PC, full colour on a free-palette render.

## Done when
kiln 2 renders with the projected texture, and game-zoom before/after sheets with BG2 are in `work/review/sprite3d-thrikreen-sheet-projection/`, with what reads at 89 px and what does not.
