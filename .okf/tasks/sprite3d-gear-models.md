---
type: task
title: 'Rendered sprites: gear models for every weapon type, shield and helmet code'
description: 'Model and render the remaining ITM animation codes (short sword, mace, dagger, spear, polearm, staff, bow, crossbow, sling, shield and helmet variants) and fit the grip to the hand.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/sprite3d-equipment-overlays.md]
touches: [tools/blender/render_sprites.py, tools/sprite3d.py]
tags: [art, sprites, blender, equipment, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T19:00:00Z
---

# Rendered sprites: gear models for every weapon type, shield and helmet code

Follow-up of [equipment overlays](/tasks/sprite3d-equipment-overlays.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
Every ITM animation code `tools/items.py` writes (`ANIM_CODE`) has a rendered overlay, and the weapons sit in the hand.

## Facts
- Rendered so far (`render_sprites.py` `GEAR`, `sprite3d.py` `GEAR`): sword `S1`, axe `AX`, shield `D3`, helmet `H1`, primitive placeholder models. Missing: `SS` `MC` `DD` `SP` `HB` `QS` `BW` `CB` `SL`; DS1 has no shield or helmet sizes yet (all `D3` / `H1`).
- A gear item is anchored at a mannequin bone (the hand point is `forearm.R`'s tail) and turned onto MPFB's bone by the rest-direction difference. On the MPFB body the grip sits at the wrist, so the hilt shows slightly above the hand; an anchor on MPFB's `wrist.R` tail or a per-item grip offset would fix it.
- Two-handed weapons (`HB`, `QS`, `S2`-style) want a two-handed hold in the attack sequences (the 2H suffixes `A2` `A4` `A6` now reuse the 1H attack; see [animation quality](/tasks/sprite3d-animation-quality.md)). Bows want a shoot sequence that draws (`SA`).
- Each gear item adds a full render pass (~1 min of EEVEE at 256 px for 13 sequences x 8 directions) and 26 BAMs (~4 MB).

## Done when
Every `ANIM_CODE` code shows in game on the rendered figure (shots), with the grip in the hand.
