---
type: task
title: 'Rendered-sprite pilot shots: move the party off Player1'
description: 'In the sprite3d gear and thri-kreen pilot scenarios the other party members stand on top of Player1 at D1RG1A (2248, 1650), so the shots hide much of the figure and its weapon; move them away (or start Player1 apart) so the review shots show the figure alone.'
status: draft
task_state: rejected
parent: sprite3d-thrikreen-gear
priority: 8
size: S
depends_on: []
touches: [tests/scenarios/pilot]
tags: [art, sprites, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T18:10:00Z
---

# Rendered-sprite pilot shots: move the party off Player1

## Why
In `sprite3d_thrikreen_gear` (work/review/sprite3d-thrikreen-gear/tk_gear_*.png, 2026-12-10) the thri-kreen stands between two party members whose sprites overlap it; the chatkcha (at most 17 px) and the west-facing weapon are hard to make out, and the same start point is used by `sprite3d_thrikreen` and `sprite3d_gear*`.

## Goal
The pilot sprite3d scenarios show Player1 with no other creature overlapping it, e.g. a `do` that moves Player2-6 a few cells away (`MoveToPoint` with `who`), or a start position for Player1 apart from the party.

## Done when
The shots of `tests/scenarios/pilot/sprite3d_thrikreen_gear.json` (and the other sprite3d pilot scenarios) show the figure with no party member over it.
