---
type: task
title: 'Rendered sprites: better animation (more keys or motion capture)'
description: 'Replace the pilot''s blocky hand-keyed poses with natural motion: more keys and easing, or free motion-capture data retargeted onto the MakeHuman rig.'
status: draft
task_state: open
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

## Notes
- Today: a few key poses per sequence on the mannequin rig, retargeted onto MPFB's default rig (`Retarget` in `tools/blender/render_sprites.py`); limbs only, no hands, feet roll, weight shift or follow-through.
- Motion capture: the user ruled out Mixamo (no Adobe account, 2026-12-02). Free candidates: the CMU Graphics Lab library (BVH conversions; check the licence), others with CC0/CC-BY terms. **Each download needs the user's OK.** BVH import is built into Blender; retarget onto the MPFB rig (MPFB has its own retargeting helpers: check `AnimationService`).
- Frame counts and speed: 15 fps by default; walk speed must match the figure's movement rate (`moverate.2da`) or feet slide: check in game.

## Done when
Every IE stance of the pilot figure has its own motion, the walk does not slide in game, and the user has seen the shots or a short capture.
