---
type: task
title: 'Rendered sprites: check the new stances in game, match the walk stride to the move rate'
description: 'Install the 13-sequence render of sprite3d-animation-quality, run sprite3d_pilot, measure foot slide on the walk against moverate.2da and tune the stride or frame count.'
status: draft
task_state: in-progress
priority: 6
size: S
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/render_sprites.py, tests/scenarios/pilot/sprite3d_pilot.json]
tags: [art, sprites, blender, animation, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Rendered sprites: check the new stances in game, match the walk stride to the move rate

Follow-up of [sprite3d-animation-quality](/tasks/sprite3d-animation-quality.md).

## Goal
Every new stance (jab A2, shoot A4, conjure CA, head turn SC, get up GU, sleep SL, twitch TW) shows in game, and the walk's feet do not slide.

## Notes
- Render and BAMs: `tools/blender/render_sprites.py` (mannequin, about 6 minutes) then `tools/sprite3d.py bam`; a copy of the 28 BAMs is in `D:\Downloads\gemrb\dsport\build\sprite3d-anim\bam` (made 2026-12-03, may be gone after a clean). Run steps: see "Not run yet" in [sprite-3d-pilot](/tasks/sprite-3d-pilot.md).
- Walk today: 8 frames at 15 fps, thigh swing +-28 degrees, legs 0.95 m: about 0.9 m per step, 1.8 m (about 108 px at 60 px/m vertically, 98 px horizontally with the 1.1 stretch, before foreshortening; camera since sprite3d-camera-signoff) per cycle in 0.53 s, i.e. a fast walk (3.3 m/s). Compare with the figure's game speed (`moverate.2da` / the animation's walk speed in GemRB, pixels per tick) from frame-to-frame shots; then shorten the swing (`seq_walk`, 28) or change the frame count (`SEQS['walk']`).
- The scenario `tests/scenarios/pilot/sprite3d_pilot.json` may need the new stances added (head turn, get up, twitch).

## Progress (2026-12-06)
- **Game speed (0.9.5 source):** 0x7F00 had no `moverate.2da` row, so it moved at its walk's frame count (8). `build_game.py` now writes a row at the PCs' rate 9 for every rendered figure it adds. That gives 7 px/tick east-west and 6 px/tick north-south at 15 ticks/s, 0.128 / 0.131 m per frame on our camera. The math is in [gemrb-asset-creation](/reference/gemrb-asset-creation.md#creature-animations-engine-source-095), "Walk speed and foot slide".
- **The old walk could not match any speed:** a sinusoidal thigh swing moves the planted foot 0.05-0.34 m per frame (measured from the foot bones in Blender); the game needs a constant 0.128 m.
- **New `seq_walk`:** 12 frames with planar two-bone IK. The contact point (heel, then flat foot, then toe) moves back 0.128 m per frame. The hips ride as high as the planted legs reach (6 cm bob), and the pelvis twist goes into the IK. Measured stance slide: 0.126-0.130 m per frame, under 0.1 px.
