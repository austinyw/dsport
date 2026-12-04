---
type: task
title: 'Rendered sprites: equipment overlays (weapon, shield, helmet)'
description: 'Render weapons, shields and helmets as separate overlay animations that GemRB draws over a 3D-rendered PC body, so what a PC wears and wields shows on its figure.'
status: draft
task_state: done
priority: 6
size: L
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/render_sprites.py, tools/sprite3d.py, tools/actors.py, tools/items.py, tools/check_anims.py, gemrb/sprite3d.json]
tags: [art, sprites, blender, equipment, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites: equipment overlays (weapon, shield, helmet)

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
A PC's equipped weapon, shield and helmet show on its rendered figure, drawn by GemRB as overlays in every stance and direction.

**Result (2026-12-03): done.** Rendered figures are now TYPE 6 `IE_ANI_TWENTYTWO`: the only type with weapon, shield and helmet overlays *and* 8 rendered directions without code mirroring (`FOUR_FILES` draws the weapon only; `CODE_MIRROR` mirrors the east half, so the light would flip). `render_sprites.py --gear` (default sword, axe, shield, helmet; placeholder primitives on MPFB's lower arms and head) renders each item in its own pass with the body as a holdout, into `frames/gear/<item>/`; `sprite3d.py bam` writes the 28 body BAMs (MHR layout) and 26 overlay BAMs per item, `WPH<code><suffix>[E]` (`S1` `AX` `D3` `H1`; size letter `H` from `gemrb/sprite3d.json`); `items.py` writes BG1 ITM animation codes per item type. `tests/scenarios/pilot/sprite3d_gear.json` passes: the sword, then the axe, shield and helm change the figure in game (sheets and shots in `D:\Downloads\gemrb\dsport\work\review\sprite3d-equipment-overlays\`). The gear is still skin-pale (no colour bytes for the overlay parts: [gear colours](/tasks/sprite3d-gear-colours.md)). Render: 4880 frames, 5 passes, about 15 min while a build ran. Details: [GemRB asset creation notes](/reference/gemrb-asset-creation.md). Follow-ups: [gear colours](/tasks/sprite3d-gear-colours.md), [gear models](/tasks/sprite3d-gear-models.md), [armour hides the shield](/tasks/sprite3d-armour-clears-shield.md).
- Suite: `harness.py --all` 128/128 before merging main. After merging main (item identification, tavern drinks, ...; 12 GemRB processes running on the machine) 118/129, failing start_menu, load_game, pause_save_*, store_*, talk_click_*serf, set_door, prisoner_free, arena_opening. `start_menu` fails the same way on main's own build (22edb5f, without this branch), so these are not from this task's change (ITM 0x22 codes, rendered BAMs; no GUIScripts change).
- Lesson: slot 3 (the off-hand) has slot type 260 (shield and weapon), so "the first slot with the weapon bit" is the off-hand; the weapon slots have type 256 exactly.

## Facts
- The pilot's TYPE 9 (`IE_ANI_TWO_FILES_3`) has no equipment parts. Types with them: `IE_ANI_FOUR_FILES` (BG2 characters, `AddLRSuffix` + `GetLREquipmentRef`, weapon only per `GetTotalPartCount`) and `IE_ANI_CODE_MIRROR` (BG1-style characters, `+3` parts: weapon, shield, helmet; but code mirroring: lit from the wrong side for the mirrored directions). Read `CharAnimations.cpp` in the shipped GemRB (`D:\Downloads\gemrb\gemrb-wt\ship`) for file names, z-order (`zOrder_*`) and which item field (ITM animation code, e.g. `S1`, `AX`) picks the overlay.
- Overlays must line up with the body frame by frame: render them from the same rig and camera, each as its own pass (the body hidden, the item kept), with the same BAM centre.

## Steps
1. Choose the animation type for rendered PCs (equipment support vs. mirroring) and record why.
2. Render pass per item model: weapon held in `wrist.R`, shield on the left forearm, helmet on `head`; body excluded from the pass but kept as a holdout so the body hides the parts behind it.
3. Write the overlay BAMs with the engine's names for each item animation code; items' ITM animation codes for the DS weapons (`tools/items.py`).
4. Scenario: a PC with a sword, then an axe, shield and helmet: shots in several directions.

## Done when
Equipping a different weapon, a shield and a helmet changes the rendered PC's figure in game (shots).
