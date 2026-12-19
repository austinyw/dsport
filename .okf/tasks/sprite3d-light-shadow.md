---
type: task
title: 'Rendered sprites: BG2-style lighting and a cast ground shadow'
description: 'Replace render_sprites.py''s single sun and flat grey sky with a contrasted key, dark fill, ambient occlusion and rim light, and render a cast ground shadow into the BAM''s shadow slot (palette index 1), judged on game-view previews against BG2.'
status: draft
task_state: open
parent: sprite3d-kiln-sheet-fidelity
priority: 5
size: M
depends_on: [/tasks/sprite3d-game-view-preview.md]
touches: [tools/blender/render_sprites.py, tools/sprite3d.py]
tags: [art, sprites, blender]
verify_none: 'art: lighting of rendered sprites, judged on review sheets; the gate still runs both games'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T00:30:00Z
---

# Rendered sprites: BG2-style lighting and a cast ground shadow

**Opened (user, 2026-12-19).** BG2's figures (`work/review/ie-sprite-scale/ie_vs_ours_x3_tight.png`) get their detail from texture noise, strong light and dark contrast, hard edges and a cast shadow, not geometry: at 61-88 px their models are a handful of blocky shapes. Our thri-kreen draws at 89 px, smooth, evenly lit, soft-edged and shadowless. The user keeps kiln 2 (the sheet-built thri-kreen, [sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md)) and asked for these steps in order: game view, lighting and shadow, seams and noise, silhouette, sheet projection.

## Why
Today: one SUN at 3.5 from the upper left and a world colour (0.35, 0.33, 0.3) at 0.6 (setup_scene). BG2's figures have deep shadows and lit edges, and a dark cast shadow under each; ours have none. Lighting applies to every figure and item at once, so it comes before any per-model work.

## Do
1. A lighting rig in setup_scene: key from DS1's upper left (as now, so figures match the areas), a weaker cool fill, a rim from behind, ambient occlusion; less world light. Keep the role pass (Workbench, flat) as it is.
2. A ground shadow: a shadow catcher under the feet, its shadow written as the frame's shadow mask, and `sprite3d.py bam` mapping it to palette index 1 (already reserved as the shadow; check how GemRB draws it).
3. Before/after sheets through `sprite3d.py preview` for the scripted mannequin, the thri-kreen and one gear item, at 1x and 3x beside BG2; note render time per figure.

## Done when
The new lighting and shadow are the default, the sheets show before/after with BG2 at game zoom, and the render time change is recorded.
