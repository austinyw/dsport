---
type: task
title: 'Art: four-armed thri-kreen concept sheet through a pose ControlNet'
description: 'SDXL base draws the thri-kreen with two arms whatever the prompt says; condition it on a four-armed A-pose blockout (Blender, headless) through the union ControlNet to get a usable front/side/back sheet.'
status: draft
task_state: proposed
priority: 7
size: M
parent: art-concept-sheets
depends_on: [/tasks/art-concept-sheets.md]
touches: [art/concept, tools/blender]
tags: [art, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T22:00:00Z
---

# Art: four-armed thri-kreen concept sheet through a pose ControlNet

## Why
In [art-concept-sheets](/tasks/art-concept-sheets.md) all three seeds gave the thri-kreen two arms despite "exactly four arms (two upper arms and two lower arms)" in the prompt; the thri-kreen is the figure the concept sheets are mostly for (anatomy for [sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md)).

## Do
- Render a grey four-armed, two-legged A-pose blockout (capsules are enough) from front, side and back side by side, headless as the other `tools/blender/` scripts do.
- Feed it to the spec's union ControlNet (`controlnet-union-sdxl-1.0`, type `depth` or `canny`, strength about 0.6-0.8) with the `thrikreen` prompt of `art/concept/make_sheets.py`; extend that script with an optional control image rather than a new one.
- Try the 3 seeds; save to `work/review/art-concept-sheets/` as before.

## Done when
A sheet with four arms in all three views exists, or the record says which strengths failed and why.
