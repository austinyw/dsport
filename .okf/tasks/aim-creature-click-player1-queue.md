---
type: task
title: 'Creature click aim queues MoveViewObject and SaveObjectLocation behind Player1''s current action'
description: 'A creature click step runs MoveViewObject and SaveObjectLocation with ExecuteString(..., 1): they wait for Player1''s walk to end, so the aim can sit until its 60-tick floor. Point clicks moved to slot 0 in aim-still-several-ticks; do the same (or another idle sender) for creature clicks.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, flaky, needs-quiet]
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
- A scenario clicks a creature while Player1 still walks from a `move` step just before (new, or an existing one changed to do so). Run it with slot 1 and with slot 0 on a quiet machine: slot 1 shows the wait (click `ticks` well above a few, or the 60-tick floor), slot 0 aims within a few ticks.
- The DS1 suite passes with slot 0.

## Status (2026-12-04, needs-user)
Not verifiable on a loaded machine. Tried: `MoveViewObject` and `SaveObjectLocation` moved to slot 0, built (`build_game.py ab`), then stressed the 7 creature-click scenarios twice each with `harness.py --all -j4 --retry 0`: 0/14 passed, every click `"click: the target is off screen", "ticks": 60`. Baseline with slot 1 (the merged code) on `talk_click_serf talk_click_far_serf`: 0/2, same failure at step 0 (Player1 not walking yet), 488 s for two scenarios. About 9 other GemRB instances from other workers were running at the time, so the harness itself was starved.

One difference to check on a quiet machine: with slot 0 the view stayed at the map corner (`"mouse": [-64, 0]`, view `[-64, 0]`), with slot 1 it moved near the target (`"mouse": [648, 1368]`). So slot 0 may not move the view at all: with the mouse over an object (the step's `hover` event comes first) the actions go to that object's queue, which can be busy. The engine side is fine for the area as sender (`Map` sets `area = this`; `GetScriptableFromObject` finds the creature by name there; `SaveObjectLocation` writes a GLOBAL).

The code change is reverted on this branch (only this note is merged). Its diff: in `DSHarness.py` step `click` with a script name, change the slot of both `ExecuteString` calls from 1 to 0.

## Quiet rerun (agent, 2026-12-07): promoted back to open (user)
No workers or other GemRB running. `harness.py --all -j4 --retry 0 talk_click_serf talk_click_far_serf` on main (db508b1b's game), with the change made only for the run and then reverted:
- Slot 1 (merged code): 2/2 PASS in 16 s; both clicks `"ticks": 4, "moved": 1, "aim": "mouse"`, `est` = `raw` = the creature's pos (runs `20261207-004358-talk_click_serf`, `20261207-004359-talk_click_far_serf`).
- Slot 0: 2/2 PASS in 16 s; same click events (`ticks` 4, `est` = `raw`) (runs `20261207-004434-*`). The view did not stay at the map corner: the 2026-12-04 failures were the loaded machine.
- These two scenarios cannot show the fix: their creature click is step 0, before Player1 walks, so slot 1 has nothing to wait behind. Hence the new "Done when": a move-then-click scenario.

## Question for the user (answered 2026-12-07, see above)
Rerun when no workers are running: `harness.py --all -j4 --retry 0 talk_click_serf talk_click_far_serf` with slot 1 (main) first, then with slot 0. If slot 0 leaves the view at the corner, try one of these instead: the creature as sender (`ExecuteString(..., <its global ID>)`, slot > 1000), or a call made while nothing is hovered. Then promote this task back to open.
