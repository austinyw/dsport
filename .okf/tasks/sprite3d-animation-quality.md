---
type: task
title: 'Rendered sprites: better animation (more keys or motion capture)'
description: 'Replace the pilot''s blocky hand-keyed poses with natural motion: more keys and easing, or free motion-capture data retargeted onto the MakeHuman rig.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, animation, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites: better animation (more keys or motion capture)

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
Stand, walk, attacks, cast, hit and die look natural on the rendered figure, and the remaining IE stances get their own motion (jab `A2`, shoot `A4`, conjure `CA`, head turn `SC`, get up `GU`, sleep, twitch), instead of reusing the nearest sequence (`sprite3d.STANCES`).

Result (2026-12-03, hand-keyed, no mocap download): 13 sequences, one per IE stance file, more keys with ease and follow-through, a foot bone; shown to the user? see Open questions.

## User answer (2026-12-03)
"Looks great": the hand-keyed motion stays; no motion capture needed. Shown as `check_d1.png` before the camera stretch ([sprite3d-camera-signoff](/tasks/sprite3d-camera-signoff.md)).

## Open questions (answered above)
- **Look at the motion**: `D:\Downloads\gemrb\dsport\build\sprite3d-anim\check_d1.png` (every sequence, direction SW, half size) or `sheet.png` (full size, directions S, SW, W, N; 3162x13312 px). Good enough, or which sequences need another pass? If hand keys are not enough, say whether a CMU (or other CC0/CC-BY) mocap download is OK.
- The BAMs (28, `D3HM*`, clown colours) are in `D:\Downloads\gemrb\dsport\build\sprite3d-anim\bam`; the in-game walk-speed check is task [sprite3d-walk-speed-ingame](/tasks/sprite3d-walk-speed-ingame.md).

## What was done
- `tools/blender/render_sprites.py`: `SEQS` now has stand 12, headturn 12 (SC), walk 8, attack 10 (A1), jab 9 (A2), shoot 10 (A4, a bow draw), conjure 12 (CA, a hand-weaving loop), cast 10 (SP), hit 5, die 10, getup 12 (GU: push up, kneel, rise), sleep 6 (SL, breathing), twitch 6 (TW). Each is a `seq_*` function returning keys `(frame, pose[, obj_rot, obj_z])`, table `KEYS`; pose conventions in the comment above `REST`. Weight shift and twists on `hips`, counter-twist on `spine`, foot roll on new `foot.L/R` bones (mapped to MPFB `foot.L/R`; `Retarget` skips bones the target rig lacks). Walk keeps the pilot's stride (28 degree thigh swing, 8 frames), keyed on every frame.
- `tools/sprite3d.py`: `STANCES` maps every stance to its own sequence; `FALLBACK` keeps older or `--seq` partial renders working; new `sheet` subcommand (contact sheet).
- Rendered (mannequin, 1952 frames, about 6 minutes) and `sprite3d.py bam`: 28 BAMs, 808 distinct frames, tallest 145 px. `--body mpfb --seq walk` renders too: the legs follow, but the MPFB arms are held far forward, **as in the pilot** (rendered both to compare): task [sprite3d-mpfb-arm-retarget](/tasks/sprite3d-mpfb-arm-retarget.md).

## Notes
- Today: a few key poses per sequence on the mannequin rig, retargeted onto MPFB's default rig (`Retarget` in `tools/blender/render_sprites.py`); limbs only, no hands, feet roll, weight shift or follow-through.
- Motion capture: the user ruled out Mixamo (no Adobe account, 2026-12-02). Free candidates: the CMU Graphics Lab library (BVH conversions; check the licence), others with CC0/CC-BY terms. **Each download needs the user's OK.** BVH import is built into Blender; retarget onto the MPFB rig (MPFB has its own retargeting helpers: check `AnimationService`).
- Frame counts and speed: 15 fps by default; walk speed must match the figure's movement rate (`moverate.2da`) or feet slide: check in game.

## Done when
Every IE stance of the pilot figure has its own motion, the walk does not slide in game, and the user has seen the shots or a short capture.
