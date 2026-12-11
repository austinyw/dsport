---
type: task
title: 'Rendered sprites: thri-kreen with long gangly arms and orange chitin, less grasshopper'
description: 'User review of the remodelled thri-kreen: better, but it reads as a grasshopper. Give it longer, more gangly arms and more orange than green chitin, then a new review set.'
status: draft
task_state: done
verify_none: 'proven by sprite3d_thrikreen (pilot, not in --all; run 2026-12-10 on this branch''s build with harness.py tests/scenarios/pilot/sprite3d_thrikreen.json --video hidden: "PASS expects 1/1", "expect ok every stance has its BAM", shots of DS1''s figure and all 8 stances show the long-armed orange thri-kreen)'
priority: 5
size: M
parent: sprite3d-thrikreen-model-review
depends_on: []
touches: [tools/blender/render_sprites.py, tests/scenarios/pilot]
tags: [art, sprites, blender, thri-kreen]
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

## Result (2026-12-10)
- Arms (`THRI_BONES`, `thrikreen_parts`, `thrikreen_pose`): all four arms long and thin (upper pair shoulder 1.48 m, elbow 1.10, wrist 0.68; lower pair 1.27 / 0.96 / 0.62), knobbly elbow and wrist joints, long claws. They hang loose (`THRI_FOLD` -12/±10, forearm -18; no longer folded mantis-style), the lower pair follows the upper at 80% (was 60%), and the upper pair's elbows bend `THRI_ELBOW` -10 more (not the weapon arm in attack/jab). In attack/jab both lower claws reach forward (upper -65 * reach).
- Body: the abdomen is a short 4-segment stub (bone end y 0.34, was 0.60), so the side view is an upright biped.
- Colour: the demo pal16 has no orange ramp (rows 0-7 natural, 8-87 test gradients), so the port now ships its own `gemrb/override/pal16.png`, written by the new `tools/pal16.py` = the demo's 88 rows + row 88 sandy orange (skin) and 89 rust orange-brown (minor). GemRB sizes the palette table by the image height (`Interface::LoadPalette`), and the built game's `override/pal16.png` is 12x90; the in-game shots show the orange. A first, lighter row 88 read pale tan in game next to DS1's figure; deepened (lightest 240,168,84, mid 192,98,30). Blender's lit materials are orange too (closeups). `sprite3d_thrikreen.json` sets skin 88, minor 89, metal 4 and first shows DS1's own thri-kreen figure (0x6F0D, shot `ds1_tk_figure`).
- Render: full set `render_sprites.py --body thrikreen --gear none` -> `sprite3d.py bam` 28 BAMs, 847 frames, tallest 122 px (was 106; the longer arms). Pilot PASS (40 s).
- Review set: `work/review/sprite3d-thrikreen-arms-colour/` (`tk_shots.png` montage with DS1's figure first, the 9 shots, `closeup_stand/attack/walk.png` 8 directions). Review task: [sprite3d-thrikreen-arms-colour-review](/tasks/sprite3d-thrikreen-arms-colour-review.md) (needs-user).
- Note: the harness strap is the major role, so it takes Player1's major colour (blue in the shots).
