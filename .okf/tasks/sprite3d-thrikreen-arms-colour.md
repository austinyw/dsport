---
type: task
title: 'Rendered sprites: thri-kreen with long gangly arms and orange chitin, less grasshopper'
description: 'User review of the remodelled thri-kreen: better, but it reads as a grasshopper. Give it longer, more gangly arms and more orange than green chitin, then a new review set.'
status: draft
task_state: open
priority: 5
size: M
parent: sprite3d-thrikreen-model-review
depends_on: []
touches: [tools/blender/render_sprites.py, tests/scenarios/pilot]
tags: [art, sprites, blender, thri-kreen, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:30:00Z
---

# Rendered sprites: thri-kreen with long gangly arms and orange chitin

## Context
- User review (2026-12-07) of the shots in `work/review/sprite3d-thrikreen-model-rework/` ([sprite3d-thrikreen-model-review](/tasks/sprite3d-thrikreen-model-review.md)): "it looks BETTER but it looks much more like a grasshopper. thri-kreen have longer, more gangly arms, are more orange than green."
- Previous remodel: [sprite3d-thrikreen-model-rework](/tasks/sprite3d-thrikreen-model-rework.md) (scripted primitives in `tools/blender/render_sprites.py`; skin pal16 row 2 olive-sand, minor row 7 green).
- What reads as grasshopper is probably the long abdomen sticking out behind, short folded forelimbs and the green colouring; the review's own question 2 already doubted the abdomen length.

## Do
- Arms: lengthen all four arms well past the waist, thin segments, visible elbows; let them hang and swing loosely (gangly), not folded against the body.
- Colour: shift the chitin to orange / sandy orange (choose pal16 rows near orange for skin and minor; check against DS1's thri-kreen figure and K'Ratchek's portrait), keep darker joints for the segment read.
- Body: shorten the abdomen under the carapace and stand the torso more upright, so the silhouette is a tall biped, not a horizontal insect.
- Re-render the pilot and write a new review set (`work/review/sprite3d-thrikreen-arms-colour/`: 8-direction close-ups and the in-game stance shots beside DS1's figure), then file `sprite3d-thrikreen-arms-colour-review` as `needs-user` with the shots' path.

## Done when
`sprite3d_thrikreen` passes on the new model, and the review set and its needs-user review task exist.
