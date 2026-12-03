---
type: task
title: 'Harness "do" with who 0 runs on the hovered actor, not always the area'
description: 'DSHarness passes slot 0 to GemRB.ExecuteString, which picks GameControl''s hover object first and the area only when nothing is hovered; area actions (Kill([ENEMY]), ChangeAIScript) can land on a creature under the mouse.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [testing, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T13:00:00Z
---

# Harness "do" with who 0 runs on the hovered actor, not always the area

## Goal
`{"do": ..., "who": 0}` always runs the action with the current area as Sender, as the DSHarness.py header promises.

## Context
- Found in [pc-stances-flaky](/tasks/pc-stances-flaky.md): `GemRB_ExecuteString` (GUIScript.cpp) with Slot 0 uses `gc->GetHoverObject()` and falls back to the map only when nothing is hovered.
- `pc_stances` runs `ChangeAIScript("",7)` as the area to turn off the arena script; on a hovered actor it would clear that actor's slot 7 instead, and the arena dialogs would come back. `arena_opening` runs `Kill([ENEMY])` the same way. Both pass today because the driver's mouse rests where no actor stands.
- Possible fix: clear the hover object before the call, or add a GUIScript call that takes the area explicitly (an engine change: see the upstream PR rules).

## Done when
A `who: 0` action runs on the area even with the mouse over a creature (a scenario proves it), or the header documents the limit and the scenarios that need the area avoid it.

## Depends on
- None

## Outcome (2026-12-03)
- `DSHarness.py`: a `do` step with `who: 0` calls `GemRB.GameControlLocateActor(-1)` before `GemRB.ExecuteString(action, 0)`; that drops GameControl's hovered actor (`SetLastActor(nullptr)`), so the call falls back to the area. Header and [Scenario format](/testing/scenario-format.md) document it and the limit.
- Proof: `tests/scenarios/harness_who0_hover.json` hovers Player1 with `GameControlLocateActor(1)`, runs `SetGlobal("DSWHO0","LOCALS",1)` with who 0 and expects the area local. A control step runs the raw `ExecuteString(..., 0)` with Player1 hovered and expects the area local unset. With the fix removed from the source the main expect fails (control still passes); with it both pass.
- Left: a hovered door, container or info point (`overMe`) still takes a who-0 action: [harness-who0-area-explicit](/tasks/harness-who0-area-explicit.md).
- Pitfall: editing `build/gui/.../DSHarness.py` for a quick experiment does nothing, `harness.py` re-syncs GUIScripts from `gemrb/GUIScripts/darksun` before each run; edit the source.
