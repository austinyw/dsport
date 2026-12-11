---
type: task
title: 'Rendered sprites: re-render every gear overlay with the two-handed sequences'
description: 'The 2H sequences exist only for S1 HB QS in the two-handed-hold worktree; a full --body mpfb --gear all render (about 40 min) gives every overlay its A2 A4 A6 frames, then sprite3d_gear_all and sprite3d_two_handed reruns.'
status: draft
task_state: proposed
parent: sprite3d-two-handed-hold
priority: 8
size: S
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T22:30:00Z
---

# Rendered sprites: re-render every gear overlay with the two-handed sequences

Follow-up of [two-handed hold](/tasks/sprite3d-two-handed-hold.md).

## Facts
- `sprite3d.py bam` writes A2 A4 A6 from `attack2h` / `jab2h`; an older frames dir without them falls back to the one-handed swings (FALLBACK), so stale BAMs still load but hold 2H weapons one-handed.

## Justification
The BAMs are not committed; whoever renders next must use the new sequences for every overlay to match the body.

## Done when
A full render with all gear, sprite3d_gear_all, sprite3d_gear_ds2 and sprite3d_two_handed pass.
