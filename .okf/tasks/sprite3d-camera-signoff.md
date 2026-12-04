---
type: task
title: 'Rendered sprites: apply the user''s camera sign-off'
description: 'After the user looks at the 50 degree / 68 px/m shots, keep the camera, revert to 45/62, or add a vertical stretch, and record the decision.'
status: draft
task_state: open
priority: 5
size: XS
depends_on: [/tasks/sprite3d-camera-angle.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, camera, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T05:30:00Z
---

# Rendered sprites: apply the user's camera sign-off

Follow-up of [sprite3d-camera-angle](/tasks/sprite3d-camera-angle.md) (its "Needs the user" section holds the question and the shot folder).

## Goal
The render camera in `tools/blender/render_sprites.py` is the one the user approved.

## User choice (2026-12-03)
Keep 50/68 and stretch vertically: restore the S-view vertical:horizontal proportion of the 45-degree camera (0.71 vs 0.64, so about +10% height), keeping the feet anchor; re-measure `stand` against the DS PC's 78 px and say whether the stretched figure now stands taller than the DS figures (if so, trim ppm so height stays ~78-80 px).

## Notes
- Options: keep 50/68 (nothing to change); revert to `--elev 45 --ppm 62`; or keep 50 and stretch vertically (`sc.render.pixel_aspect_x` / `_y`, or a larger ortho scale in X), re-measuring the `stand` height against the DS PC's 78 px.
- Re-render, `sprite3d.py bam` + `install`, run `sprite3d_pilot` and show the shots if anything changed.

## Done when
The user's choice is in the code with a comment saying who decided and when, and the camera-angle task is marked done.
