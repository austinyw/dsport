---
type: task
title: 'Rendered sprites: thri-kreen gear overlays (size K)'
description: 'Render the GEAR items (and a chatkcha) held by the thri-kreen figure as WPK* overlays, so an equipped thri-kreen shows its weapon.'
status: draft
task_state: done
verify_none: 'proven by sprite3d_thrikreen_gear (pilot, not in --all: it needs the rendered BAMs; run 2026-12-10 on this branch''s DS1 build with harness.py tests/scenarios/pilot/sprite3d_thrikreen_gear.json --video hidden: "PASS expects 3/3", the WPKS1/WPKCK overlays found by HasResource, shots in work/review/sprite3d-thrikreen-gear)'
parent: sprite3d-nonhuman-rigs
priority: 7
size: M
depends_on: [/tasks/sprite3d-nonhuman-rigs.md, /tasks/sprite3d-thrikreen-model-rework.md]
touches: [tools/blender/, tools/sprite3d.py, gemrb/sprite3d.json]
tags: [art, sprites, blender, thri-kreen]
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

## Result
- `render_sprites.py --body thrikreen --gear weapons` (new `GEAR_SETS` alias: every GEAR item but shield and helmet) rendered the body and 12 weapons in 22 min (EEVEE, 13104 lit frames + role pass); `sprite3d.py bam --prefix D3TK --size K` made 28 body BAMs and 312 `WPK*` overlays; the DS1 build added `0x7f01 D3TK gear AX BW CB CK DD HB MC QS S1 SL SP SS`.
- Chatkcha: a new `chatkcha` GEAR model (flat hub, three blades in the swing plane, crystal in the metal role), ITM code `CK` for item type dart (`items.py` `ANIM_CODE[DART]`, `sprite3d.GEAR`); DS1's chatkcha DI01010 (type 24) now carries `CK`.
- Grip checked first in a side view (`--seq attack --gear sword,chatkcha`): the hilt sits among the upper right claws at the forearm's tail, no offset needed.
- In game (`tests/scenarios/pilot/sprite3d_thrikreen_gear.json`, PASS 3/3): the long sword shows in `tk_gear_sword_e` and `tk_gear_sword_attack`; the chatkcha (17 px tall at most) shows as a small grey wedge at the claw in `tk_gear_chatkcha_attack`. Facing west the weapon is in the far hand, under the body (draw order), so `_w` shots show little. Gate: DS1 15/15 and DS2 12/12 passed.
