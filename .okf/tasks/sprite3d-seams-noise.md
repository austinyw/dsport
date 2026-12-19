---
type: task
title: 'Rendered sprites: dark seams and surface noise readable at game size'
description: 'Add cavity darkening and bump/normal detail for plate seams and ridges, and surface noise, so figures show BG2-like 1-2 px dark lines and mottling at game size; settle with sprite3d-grime-default how much of the existing grime pass is on by default.'
status: draft
task_state: open
parent: sprite3d-kiln-sheet-fidelity
priority: 5
size: M
depends_on: [/tasks/sprite3d-light-shadow.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender]
verify_none: 'art: surface shading of rendered sprites, judged on review sheets'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T00:30:00Z
---

# Rendered sprites: dark seams and surface noise readable at game size

**Opened (user, 2026-12-19).** BG2's figures (`work/review/ie-sprite-scale/ie_vs_ours_x3_tight.png`) get their detail from texture noise, strong light and dark contrast, hard edges and a cast shadow, not geometry: at 61-88 px their models are a handful of blocky shapes. Our thri-kreen draws at 89 px, smooth, evenly lit, soft-edged and shadowless. The user keeps kiln 2 (the sheet-built thri-kreen, [sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md)) and asked for these steps in order: game view, lighting and shadow, seams and noise, silhouette, sheet projection.

## Why
BG2's detail is texture: mottled hides, scales, dark seams 1-2 px wide. Our figures are flat-shaded volumes. The grime pass (`--grime`, [sprite3d-grime-pass](/tasks/sprite3d-grime-pass.md)) adds dust and scuffs but is off by default ([sprite3d-grime-default](/tasks/sprite3d-grime-default.md) waits on the user's pick); it has no seams.

## Do
1. Cavity / AO-based darkening in the material (seams between rigid parts and the skin, folds).
2. Bump detail per material role: chitin plates (segment lines, ridges), hide, bone; procedural, in rest-pose coordinates (the grime pass's `rest` attribute) so it does not swim in the walk.
3. Judge on `sprite3d.py preview` sheets at 1x and 3x beside BG2; record what shows at 89 px and what does not.
4. Agree the default with sprite3d-grime-default (one look, not two passes fighting).

## Done when
Seams and noise are in the default render, the sheets show before/after at game zoom, and the grime default is settled or handed to the user with the sheets.
