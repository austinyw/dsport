---
type: task
title: 'Rendered sprites: no foot slide on the MPFB body walk'
description: 'seq_walk IK is solved for the mannequin leg; --body mpfb retargets those rotations onto longer MPFB legs, so its planted foot moves at a different speed than the game (0.128 m per frame). Solve the IK on the MPFB leg lengths, or retarget positions.'
status: draft
task_state: proposed
parent: sprite3d-walk-speed-ingame
priority: 7
size: S
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, animation, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T18:00:00Z
---

# Rendered sprites: no foot slide on the MPFB body walk

Follow-up of [sprite3d-walk-speed-ingame](/tasks/sprite3d-walk-speed-ingame.md).

## Goal
With `--body mpfb` the planted foot moves back at the game's walk speed (0.128 m per frame east-west, see "Walk speed and foot slide" in [gemrb-asset-creation](/reference/gemrb-asset-creation.md)), as the mannequin's does (0.126-0.130 m measured).

## Notes
- `seq_walk` solves a planar two-bone IK for the mannequin's leg (`LEG_HIP`, `LEG_THIGH`, `LEG_SHIN`, `SOLE`). `Retarget` then copies the joint rotations onto MPFB's `upperleg01` / `lowerleg01` / `foot`, whose lengths differ, so the stride scales with the leg length and the foot slides.
- Options: read the MPFB leg bone lengths and foot sole in `build_mpfb` and pass them to `seq_walk` (the IK takes them as parameters), or set the hips' height from the MPFB rig.
- Measure the slide as in the parent task: a Blender script that prints the foot mesh's heel and toe sole corners per walk frame (the parent's `build/footbones.py` approach: exec render_sprites.py without `main()`, build the figure, `animate`, `frame_set` each walk frame).
