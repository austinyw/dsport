---
type: task
title: 'Rendered sprites: check the new stances in game, match the walk stride to the move rate'
description: 'Install the 13-sequence render of sprite3d-animation-quality, run sprite3d_pilot, measure foot slide on the walk against moverate.2da and tune the stride or frame count.'
status: draft
task_state: open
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
