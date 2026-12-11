---
type: task
title: 'Rendered sprites: no foot slide on the MPFB body walk'
description: 'seq_walk IK is solved for the mannequin leg; --body mpfb retargets those rotations onto longer MPFB legs, so its planted foot moves at a different speed than the game (0.128 m per frame). Solve the IK on the MPFB leg lengths, or retarget positions.'
status: draft
task_state: done
verify_none: 'Blender-only change (render_sprites.py seq_walk / build_mpfb; the game build does not run Blender and no scenario renders sprites): measured with tools/blender/walk_feet.py --body mannequin|thrikreen|mpfb and a fixed-vertex trace, numbers in Result'
parent: sprite3d-walk-speed-ingame
priority: 7
size: S
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, animation]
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

## Result
Done 2026-12-10. The walk IK now runs on a per-body leg geometry `LEG` (rest hip height, the sole's x, thigh and shin as sagittal (y, z) vectors, heel and toe relative to the ankle); the mannequin's values are unchanged and `build_mpfb` measures MPFB's (`mpfb_leg`: rig bone heads, foot/toe-weighted mesh vertices with the MASK modifier off). `walk_leg_ik` takes each bone's rest direction off, so MPFB's forward-leaning thigh is solved exactly. Two further fixes found while measuring: the pelvis twist moves the planted sole by the sole's x (MPFB's legs splay out to x 0.21 at the ankle against 0.11 at the hip), and the pelvis roll (3 degrees) lifts or lowers it, so `seq_walk` takes both off at the sole's x.
- MPFB before (main, `walk_feet.py` corners): heel lands 3.7 cm above the ground, contact moves 0.115-0.151 m per frame, toe sinks 1.6 cm.
- MPFB after: a fixed heel vertex moves 0.127 / 0.127 / 0.128 / 0.127 m per frame (f00-f04) at z 0.000 to +0.001 m on the ground, a fixed toe vertex 0.127 / 0.127 / 0.128 m (f04-f07) at z +0.002 to +0.005 m. The corner picker (`walk_feet.py`, max(y - z)) reads 0.117 m at heel strike because the rounded heel's back-most vertex changes as the foot pitches; the fixed vertex shows no slide.
- Mannequin: 0.126-0.130 m as before; the roll compensation moved the flat heel from z -0.006 to -0.001 m. Thri-kreen: y identical to main (0.125-0.128 m), z +0.004 to +0.007 m (its claw cones' own rest height; main's roll hid it at +0.002).
- `walk_feet.py --body mpfb` now works (MPFB body as in `main()`, foot vertices by deform weight). Side-view render of the MPFB walk checked (build/mpfb_walk, not committed): knees forward, feet on the ground line.
- Docs: "Walk speed and foot slide" in gemrb-asset-creation.md updated.
