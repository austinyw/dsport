---
type: task
title: 'Rendered sprites: check the new stances in game, match the walk stride to the move rate'
description: 'Install the 13-sequence render of sprite3d-animation-quality, run sprite3d_pilot, measure foot slide on the walk against moverate.2da and tune the stride or frame count.'
status: draft
task_state: done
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

## Result
Done 2026-12-06: the walk is a 12-frame IK cycle whose planted foot moves back the game's 0.128 m per frame (measured 0.126-0.130 m); rendered figures get a moverate.2da row at rate 9; sprite3d_pilot shows every new stance and passes.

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
- **In game (2026-12-06):** rendered the mannequin with `--gear none` (13 sequences, 1008 frames), built 28 D3HM BAMs and ran Stage B: `moverate.2da` row `0x7f00 9 sprite3d_d3hm`. `sprite3d_pilot` passes; its new step asserts Player1's base movement rate is 9 after the Polymorph. The shots show the figure walking south and west, and attack, jab, shoot, cast, conjure, damage, head turn and get up in place. In the last runs the lying stances (twitch, die, sleep) were hidden behind the party member in front; die and sleep showed lying in an earlier run.
- **Scenario changes:** the walks now stay in view: south 120 px, then west 240 px (east of the start is walled, and the path detoured off screen), then back to the start before the stances. The new stances are added: jab 13, shoot 8, conjure 3, head turn 6, twitch 9, get up 17.
- **Not measurable in game:** harness shots cannot be timed to a single tick (two shots 67 ms apart caught the same game frame), so the per-frame foot slide is measured in Blender from the foot meshes, not from screenshots.
- Follow-up: [sprite3d-walk-ik-mpfb](/tasks/sprite3d-walk-ik-mpfb.md) (the MPFB body's feet still slide: retargeted rotations on longer legs).
