---
type: task
title: 'Rendered sprites: apply the user''s camera sign-off'
description: 'After the user looks at the 50 degree / 68 px/m shots, keep the camera, revert to 45/62, or add a vertical stretch, and record the decision.'
status: draft
task_state: done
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

## Result (2026-12-04)
- `render_sprites.py`: new `--stretch` (default 1.1 = 0.71 / 0.64), a horizontal squeeze by pixel aspect (`pixel_aspect_x`, camera `sensor_fit` VERTICAL, so `ortho_scale` stays the frame height): vertically `--ppm`, horizontally ppm / stretch px/m; `frames.json` records `stretch`. Comment names the user's choice and date.
- **Height vs DS:** the DS human PC's stand (`DPC00G1`, cycle 0) is 78 px of opaque rows. The mannequin's `stand` at 50/68 was 86-95 px (S 90, W 95, N 86): taller than the DS figures, so ppm was trimmed to **60**: stand 75-84 px over the 8 directions (S 79, N 75-76, W 80-83), mean 79; 30 px wide at S (38 at 68 without the stretch). Feet anchor now (128, 157) (read from `frames.json`, the BAM centre).
- Re-rendered all frames, `sprite3d.py bam` + `install`, `sprite3d_pilot` passes; the mannequin stands among the DS party at their height. Shots and a `stand` sheet (S, W, N, E; left of each pair 50/68 unstretched, right 50/60 stretched): `D:\Downloads\gemrb\dsport\work\review\sprite3d-camera-signoff\` (outside git).
