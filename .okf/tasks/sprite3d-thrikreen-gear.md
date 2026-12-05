---
type: task
title: 'Rendered sprites: thri-kreen gear overlays (size K)'
description: 'Render the GEAR items (and a chatkcha) held by the thri-kreen figure as WPK* overlays, so an equipped thri-kreen shows its weapon.'
status: draft
task_state: open
parent: sprite3d-nonhuman-rigs
priority: 7
size: M
depends_on: [/tasks/sprite3d-nonhuman-rigs.md, /tasks/sprite3d-thrikreen-model-rework.md]
touches: [tools/blender/, tools/sprite3d.py, gemrb/sprite3d.json]
tags: [art, sprites, blender, thri-kreen, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Rendered sprites: thri-kreen gear overlays (size K)

Follow-up of [sprite3d-nonhuman-rigs](/tasks/sprite3d-nonhuman-rigs.md).

## Goal
The thri-kreen figure (0x7F01, `D3TK`, avatars.2da SIZE `K`) draws its equipped weapon, as the human figure does with `WPH*`.

## Notes
- `render_sprites.py --body thrikreen` uses the mannequin's bone names for the upper arm pair, so `build_gear(arm, arm, {}, GEAR_NAMES)` already parents items to `forearm.R`; the hand sits at the forearm tail (0.94 m rest height, not 0.90). Check the grip in a side view (`--seq attack --gear sword`) before the full 13-pass render.
- Render with `--gear all`, then `sprite3d.py bam <frames> build/sprite3d/bam --prefix D3TK --size K`.
- Thri-kreen do not wear helmets or carry shields in DS; consider rendering only weapons. A chatkcha (thrown wedge) has no ITM animation code yet: pick one and add it to `items.py` `ANIM_CODE` and `sprite3d.py` `GEAR`.

## Done when
`tests/scenarios/pilot/sprite3d_thrikreen.json` (or a gear variant) shows the thri-kreen with a weapon in the attack shot.
