---
type: task
title: 'Rendered sprites: two-handed hold for polearm, staff and two-handed attacks'
description: 'The 2H attack suffixes (A2 A4 A6) reuse the one-handed swings, so a halberd or staff is held in the right fist alone; key a two-handed grip and render it for the 2H sequences.'
status: draft
task_state: proposed
parent: sprite3d-gear-models
priority: 8
size: M
touches: [tools/blender/render_sprites.py, tools/sprite3d.py]
tags: [art, sprites, blender, equipment, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Rendered sprites: two-handed hold for polearm, staff and two-handed attacks

Follow-up of [gear models](/tasks/sprite3d-gear-models.md).

## Facts
- `render_sprites.py` `GEAR` now has every ITM animation code; the long ones (`halberd` HB, `staff` QS, `spear` SP) point forward from the right fist with 0.35-0.45 m behind the hand, held one-handed in every sequence.
- GemRB picks `A2` `A4` `A6` (slash, backslash, jab) for a two-handed `WeaponType`; `sprite3d.py` writes them from the one-handed sequences ([animation quality](/tasks/sprite3d-animation-quality.md)). A body BAM and every gear overlay share the suffix, so 2H sequences need their own rendered body frames plus a pass per gear item (about 1 min EEVEE per item each).
- The left hand would have to reach the haft: a pose with `forearm.L` brought across, or an IK target on the haft.

## Done when
A halberd and a staff attack with both hands on the haft in game (shots), one-handed weapons unchanged.
