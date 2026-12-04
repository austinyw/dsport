---
type: task
title: 'Creature click aim queues MoveViewObject and SaveObjectLocation behind Player1''s current action'
description: 'A creature click step runs MoveViewObject and SaveObjectLocation with ExecuteString(..., 1): they wait for Player1''s walk to end, so the aim can sit until its 60-tick floor. Point clicks moved to slot 0 in aim-still-several-ticks; do the same (or another idle sender) for creature clicks.'
status: draft
task_state: in-progress
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T16:00:00Z
---

# Creature click aim waits for Player1's walk

## Goal
A creature click's view move and position lookup run at once, even while Player1 still walks from an earlier step.

## Context
- Found in [aim-still-several-ticks](/tasks/aim-still-several-ticks.md): `GemRB.ExecuteString(action, slot)` adds the action in front of the sender's queue (`GameScript::ExecuteString` -> `AddActionInFront`), which still waits for the sender's current action. With slot 1, `MoveViewPoint` waited behind Player1's walk (`yes_no_exit`, up to ~17 s); that task moved the point click's `MoveViewPoint` to slot 0 (hovered object, else the area).
- `DSHarness` step `click` with a script name still runs `MoveViewObject` and `SaveObjectLocation("GLOBALDSHCLK", ...)` on slot 1, so `Aim` has no Pos (`DSHCLK` 0) and no view move until Player1's current action ends.
- Slot 0 runs on `gc->GetHoverObject()` when the mouse hovers something (that object's queue), else on the area. Check that `SaveObjectLocation` works with the area as sender (it writes a GLOBAL variable).

## Approach
1. Move both calls to slot 0; check `SaveObjectLocation` from the area sets `DSHCLK`.
2. Stress `record_dialog_starts`, `talk_click_far_serf` and other creature-click scenarios with `harness.py --all -j4 --retry 0` (copies by repeating names); compare `ticks` in the click events with before.

## Done when
Creature clicks aim within a few ticks after a `move` step, and the DS1 suite passes.
