---
type: task
title: 'Rendered sprites: equipment overlays (weapon, shield, helmet)'
description: 'Render weapons, shields and helmets as separate overlay animations that GemRB draws over a 3D-rendered PC body, so what a PC wears and wields shows on its figure.'
status: draft
task_state: open
priority: 6
size: L
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/render_sprites.py, tools/sprite3d.py, tools/actors.py]
tags: [art, sprites, blender, equipment, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites: equipment overlays (weapon, shield, helmet)

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
A PC's equipped weapon, shield and helmet show on its rendered figure, drawn by GemRB as overlays in every stance and direction.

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
