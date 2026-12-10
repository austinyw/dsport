---
type: task
title: 'Rendered sprites: the shoot pose raises the bow arm on the MPFB body'
description: 'seq_shoot aims the left arm forward on the mannequin, but on the MPFB body the left arm hangs out to the side, so the bow never stands up in front of the figure.'
status: draft
task_state: done
parent: sprite3d-gear-models
priority: 7
size: S
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender]
verify_none: 'a pose change in the Blender renderer only: no scenario in --all draws rendered sprites (they need locally rendered BAMs); proven by rendering --seq shoot --gear bow on the mannequin and MPFB, shots in work/review/sprite3d-mpfb-shoot-pose'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Rendered sprites: the shoot pose raises the bow arm on the MPFB body

Follow-up of [gear models](/tasks/sprite3d-gear-models.md).

**Result (2026-12-10): done.** The retarget was not at fault: the mannequin showed the same pose. `seq_shoot` turned the torso to the figure's left (`hips` Y +10, `spine` Y +22/+26), which took the left shoulder back, and its `upper_arm.L` Z 12 only twisted the raised arm, so the bow arm pointed about 30° out to the left. Now the torso turns right (`hips` -10, `spine` -22/-26, `head` +20 looks ahead) and `upper_arm.L` (-88, -32, 0) / (-88, -36, 0) / (-84, -36, 0) yaws the arm back by the torso's turn. Rendered `--body mpfb --seq shoot --gear bow` (and the mannequin), frame 05: in W/E the left arm is level and the bow stands upright in front of the hand; in N it points away; diagonals reach forward with the bow upright; in S it points at the 50° camera, so it projects downward (the bow is centred on the hand, ~48 px tall vs ~55 px foreshortened). Shots: `D:\Downloads\gemrb\dsport\work\review\sprite3d-mpfb-shoot-pose\`. BAMs not rebuilt (`build/sprite3d/bam` is made by a full render run).

## Facts
- `seq_shoot` keys `aim` with `upper_arm.L` (-88, 0, 12) and `forearm.L` (0, 0, 0): the left arm straight forward, the bow hand out front. On the MPFB body (`--body mpfb`, class `Retarget`) the shoot frames show the left arm hanging and swung out to the side (front view `shoot_d0_*`, 2026-12-04), while the right arm rises above the head. So the bow (anchored in the left hand, `GEAR['bow']`, limbs along Y so it stands upright when the arm aims) hangs at the hip.
- Check the mannequin (`--body mannequin --seq shoot`) first: if it aims there, the fault is in the retarget of `upper_arm.L` (MPFB_ARM_DOWN rest correction, left side).
- Quick check: `blender.exe --background --factory-startup --python tools/blender/render_sprites.py -- build/sprite3d/preview --body mpfb --seq shoot --gear bow`, then composite `shoot_d0_05.png` and `gear/bow/shoot_d0_05.png`.

## Done when
In the shoot frames (`SA`) the left arm points forward and the bow stands upright in front of the figure, in the front and side views.
