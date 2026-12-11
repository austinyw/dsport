---
type: task
title: 'Rendered sprites: two-handed ready and walk stances'
description: 'G1 (walk, ready, stand) is one BAM for every weapon type, so a halberd or staff hangs from the right fist alone outside the attack; look at how GemRB picks the ready cycle for a 2H weapon and give it a two-handed hold.'
status: draft
task_state: proposed
parent: sprite3d-two-handed-hold
priority: 8
size: S
tags: [art, sprites, blender, equipment]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T22:30:00Z
---

# Rendered sprites: two-handed ready and walk stances

Follow-up of [two-handed hold](/tasks/sprite3d-two-handed-hold.md).

## Facts
- `sprite3d.py` `STANCES['G1']`: walk, ready (cycle 16) and stand share one file; the in-game shots of sprite3d_two_handed show the polearm hanging one-handed while standing.
- `grip_left` / `every_frame` in `render_sprites.py` can key any sequence two-handed.

## Justification
A polearm fighter stands one-handed between two-handed swings; the hold changes mid-fight.

## Done when
A 2H weapon is held with both hands in the ready stance in game (shots), or the engine is shown to offer no separate 2H ready cycle.
