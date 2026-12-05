---
type: task
title: 'Rendered sprites: the shoot pose raises the bow arm on the MPFB body'
description: 'seq_shoot aims the left arm forward on the mannequin, but on the MPFB body the left arm hangs out to the side, so the bow never stands up in front of the figure.'
status: draft
task_state: proposed
parent: sprite3d-gear-models
priority: 7
size: S
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Rendered sprites: the shoot pose raises the bow arm on the MPFB body

Follow-up of [gear models](/tasks/sprite3d-gear-models.md).

## Facts
- `seq_shoot` keys `aim` with `upper_arm.L` (-88, 0, 12) and `forearm.L` (0, 0, 0): the left arm straight forward, the bow hand out front. On the MPFB body (`--body mpfb`, class `Retarget`) the shoot frames show the left arm hanging and swung out to the side (front view `shoot_d0_*`, 2026-12-04), while the right arm rises above the head. So the bow (anchored in the left hand, `GEAR['bow']`, limbs along Y so it stands upright when the arm aims) hangs at the hip.
- Check the mannequin (`--body mannequin --seq shoot`) first: if it aims there, the fault is in the retarget of `upper_arm.L` (MPFB_ARM_DOWN rest correction, left side).
- Quick check: `blender.exe --background --factory-startup --python tools/blender/render_sprites.py -- build/sprite3d/preview --body mpfb --seq shoot --gear bow`, then composite `shoot_d0_05.png` and `gear/bow/shoot_d0_05.png`.

## Done when
In the shoot frames (`SA`) the left arm points forward and the bow stands upright in front of the figure, in the front and side views.
