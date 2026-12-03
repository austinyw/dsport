---
type: task
title: 'Harness "do" with who 0 runs on the hovered actor, not always the area'
description: 'DSHarness passes slot 0 to GemRB.ExecuteString, which picks GameControl''s hover object first and the area only when nothing is hovered; area actions (Kill([ENEMY]), ChangeAIScript) can land on a creature under the mouse.'
status: draft
task_state: open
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
