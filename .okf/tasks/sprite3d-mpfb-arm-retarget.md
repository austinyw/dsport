---
type: task
title: 'Rendered sprites: MPFB body holds its arms far forward'
description: 'With --body mpfb the retargeted upper arms point forward (near horizontal) where the mannequin''s hang down; fix Retarget / MPFB_ARM_DOWN.'
status: draft
task_state: open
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
