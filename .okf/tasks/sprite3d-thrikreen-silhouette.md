---
type: task
title: 'Rendered sprites: kiln 2 thri-kreen silhouette for the game''s 50-degree camera'
description: 'Reshape kiln 2 for the game camera: a smaller back shell that no longer hides the head from the south, more negative space between limbs and body, a slightly larger head; add a check that scores each direction''s game-camera silhouette against the sheet and the DS1 sprite.'
status: draft
task_state: open
parent: sprite3d-kiln-sheet-fidelity
priority: 5
size: M
depends_on: [/tasks/sprite3d-thrikreen-kiln2-adopt.md]
touches: [tools/blender/kiln_sheet.py, tools/silhouette_check.py]
tags: [art, sprites, blender]
verify_none: 'art: figure shape, judged on review sheets and the silhouette score'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T00:30:00Z
---

# Rendered sprites: kiln 2 thri-kreen silhouette for the game's 50-degree camera

**Opened (user, 2026-12-19).** BG2's figures (`work/review/ie-sprite-scale/ie_vs_ours_x3_tight.png`) get their detail from texture noise, strong light and dark contrast, hard edges and a cast shadow, not geometry: at 61-88 px their models are a handful of blocky shapes. Our thri-kreen draws at 89 px, smooth, evenly lit, soft-edged and shadowless. The user keeps kiln 2 (the sheet-built thri-kreen, [sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md)) and asked for these steps in order: game view, lighting and shadow, seams and noise, silhouette, sheet projection.

## Why
At game zoom kiln 2 reads as squat and hunched: its domed back shell covers the head in the south-facing frames, and limbs merge with the body. BG2's troll reads because of the gaps between its limbs and body. The sheet's front, side and back views do not show the 50-degree camera, so this is a design-for-camera step, not more fidelity to the sheet.

## Do
1. `tools/silhouette_check.py`: for each of the 8 directions, the game-camera silhouette (role pass or alpha) scored for readability: head visible (not covered), limb/body separation (negative space share), outline overlap with the DS1 sprite's frames scaled to height; JSON plus an overlay sheet.
2. Reshape in kiln_sheet.py: flatter, lower shell; arms and legs held a little off the body in REST; head about 10 % larger; keep the sheet's measured joints and the walk's foot fix.
3. Re-render and compare before/after through `sprite3d.py preview`.

## Done when
The head shows in every direction, the check runs as a tool with a `--selftest`, and before/after sheets plus scores are in `work/review/sprite3d-thrikreen-silhouette/`.
