---
type: task
title: 'Rendered sprites: MPFB body holds its arms far forward'
description: 'With --body mpfb the retargeted upper arms point forward (near horizontal) where the mannequin''s hang down; fix Retarget / MPFB_ARM_DOWN.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, animation, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Rendered sprites: MPFB body holds its arms far forward

Found in [sprite3d-animation-quality](/tasks/sprite3d-animation-quality.md).

## Goal
`render_sprites.py --body mpfb` poses the arms as the mannequin does (hanging at rest, swinging about 22 degrees in the walk).

## Notes
- Seen 2026-12-03 on `--body mpfb --seq walk`, direction W: both upper arms are raised forward about 60-80 degrees on every frame, the sword arm near horizontal. The pilot's script (commit 2e1dfd3) does the same, so it predates the new keys; the legs, hips and feet retarget well.
- Suspects: the order `r @ self.base[d]` in `Retarget.key` (the rest correction applied in armature axes before or after the pose rotation), or `MPFB_ARM_DOWN` (0.16, 0, -1) not matching MPFB's arm rest axes, or the `lowerarm01` bend axis. Test with the `stand` sequence: arms should hang beside the body.
- Check with a quick render: `blender.exe --background --python tools/blender/render_sprites.py -- build/sprite3d/mpfb --body mpfb --seq stand`, then look at `stand_d2_00.png` (side view).

## Result (2026-12-04)
Done. The upper arm was already hanging right; the forward reach was MPFB's A-pose forearm (`lowerarm01` rests bent about 50 degrees forward of the upper arm), carried along unchanged because only `upperarm01` had a rest correction. `MPFB_ARM_DOWN` now corrects `lowerarm01.L/R` too, and `Retarget.key` solves each mapped bone's local rotation from its parent's actual pose (walking MPFB's rig from the root, unmapped shoulder and twist bones following at rest): a mapped bone gets the armature orientation G B Md, with G the mannequin bone's accumulated rotation. Checked in Blender: with no rotation both arm bones point (0.16, 0, -0.99); with `upper_arm.L` at -30 degrees X both swing 30 degrees forward. Renders of `stand`, `walk` and `attack` (`--body mpfb`) show the arms hanging beside the body at rest and swinging like the mannequin's, with sword and shield placed as on the mannequin. The grip still sits at the wrist on MPFB (already in [sprite3d-gear-models](/tasks/sprite3d-gear-models.md)). No game build or harness run: the build only reads the rendered frames, and `sprite3d_pilot` is not in `--all`.
