---
type: task
title: 'Rendered sprites: gear models for every weapon type, shield and helmet code'
description: 'Model and render the remaining ITM animation codes (short sword, mace, dagger, spear, polearm, staff, bow, crossbow, sling, shield and helmet variants) and fit the grip to the hand.'
status: draft
task_state: done
priority: 7
size: M
depends_on: [/tasks/sprite3d-equipment-overlays.md]
verify_none: 'the proof is pilot scenarios outside --all (they need the rendered BAMs): pilot/sprite3d_gear_all, pilot/sprite3d_gear_ds2 and pilot/sprite3d_gear passed in the worktree, shots in work/review/sprite3d-gear-models'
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

**Result (2026-12-04): done.** `render_sprites.py` `GEAR` models all 13 codes (new: short sword `SS`, dagger `DD`, mace `MC`, spear `SP`, halberd `HB`, staff `QS`, bow `BW` and crossbow `CB` in the left hand, sling `SL`; pieces may carry their own material, so hafts are wood in the leather role); `--gear` defaults to all (13 passes, ~35 min EEVEE, 366 BAMs). Grip: MPFB's `lowerarm01` ends mid-forearm, so the hand point now spans `lowerarm01`-`lowerarm02` and a hand-held item sits at `metacarpal2`'s tail, parented to it. In game: `tests/scenarios/pilot/sprite3d_gear_all.json` (DS1: SS DD MC HB QS BW SL) and `sprite3d_gear_ds2.json` (DS2 spear) pass, each weapon shows in the fist facing S/W/E (shots and sheet in `D:\Downloads\gemrb\dsport\work\review\sprite3d-gear-models\`). `CB` has no item in either game, so it is rendered but not seen in game. The gear scenarios also needed `Explore()` and SF_ALWAYSCENTER: their shots were fog or the map's top-left corner (pitfalls.md), `sprite3d_gear.json` fixed the same way. Follow-ups: [shoot pose on MPFB](/tasks/sprite3d-mpfb-shoot-pose.md) (the bow arm hangs), [two-handed hold](/tasks/sprite3d-two-handed-hold.md).
## Facts
- Rendered so far (`render_sprites.py` `GEAR`, `sprite3d.py` `GEAR`): sword `S1`, axe `AX`, shield `D3`, helmet `H1`, primitive placeholder models. Missing: `SS` `MC` `DD` `SP` `HB` `QS` `BW` `CB` `SL`; DS1 has no shield or helmet sizes yet (all `D3` / `H1`).
- A gear item is anchored at a mannequin bone (the hand point is `forearm.R`'s tail) and turned onto MPFB's bone by the rest-direction difference. On the MPFB body the grip sits at the wrist, so the hilt shows slightly above the hand; an anchor on MPFB's `wrist.R` tail or a per-item grip offset would fix it.
- Two-handed weapons (`HB`, `QS`, `S2`-style) want a two-handed hold in the attack sequences (the 2H suffixes `A2` `A4` `A6` now reuse the 1H attack; see [animation quality](/tasks/sprite3d-animation-quality.md)). Bows want a shoot sequence that draws (`SA`).
- Each gear item adds a full render pass (~1 min of EEVEE at 256 px for 13 sequences x 8 directions) and 26 BAMs (~4 MB).

## Done when
Every `ANIM_CODE` code shows in game on the rendered figure (shots), with the grip in the hand.
