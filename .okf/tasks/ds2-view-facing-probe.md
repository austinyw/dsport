---
type: task
title: 'DS2 REQUEST 38/49 facing: scenario check of translated VIEW_CELL and Face'
description: 'ds2_request_codes covers FADE, SPEECH and SET_ALLEGIANCE through translated scripts; VIEW_CELL (MoveViewPoint) and SET_FIELD 32 (Face) still have no scenario that reads their effect.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
parent: ds2-request-codes-real-scenario
touches: [tests/scenarios/ds2_request_codes.json, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [testing, ds2, translation]
---

# DS2 REQUEST 38/49 facing: scenario check of translated VIEW_CELL and Face

## Goal
Show in a scenario that a translated DS2 script's `MoveViewPoint` (REQUEST 38) moves the view and its `Face(n)` (REQUEST 49 field 32, `actions.ds_facing_ie`) turns the actor.

**Result (2026-12-06):** `ds2_request_codes` checks D2RG3304's translated `MoveViewObject("DS172",0)` (the VIEW_CELL-at-an-object form; D2RG33 has no reachable `MoveViewPoint` without a TODO loop) with a new DSHarness `view` step: off Matthias before (view [3176.2502]), on him after the dialog (read [648.2229] = estimate; the same run without `DSRG172_147` fails it). New `ds2_request_facing` reads D2RG3908's `Face(4)` on DS264 with GemRB's `IsRotation`, added to trigger.ids as 0x40E8.

## Context
- [ds2-request-codes-real-scenario](/tasks/ds2-request-codes-real-scenario.md) moved `ds2_request_codes` to D2RG33's init and the D2RG3304 move trigger (FADE, SPEECH, allegiance). No IE trigger reads the view position or an actor's orientation.
- The harness keeps the view on the party (`SF_CENTERONACTOR`, `recenter`), which may undo a script's `MoveViewPoint` before a probe reads it. `GemRB.GetAreaInfo()` PositionX/Y is the area point under the mouse (the window centre), see `DSHarness.Aim`.
- Candidates: D2RG3C's init ends with `MoveViewPoint([552.744],0)` on some GF187/GF279 paths; `Face(n)` appears in D2RG39, D2RG3908, D2RG3A, DS374/375/475-478 and dialog S2185ED6.

## Approach
- Add a `py` probe for the view centre (GetAreaInfo with the mouse at the centre, recentring off) and, if GUIScript exposes none, a way to read an actor's orientation (or decide one is not worth adding).
- Trigger one translated script that runs each action and assert the effect.

## Done when
- A scenario asserts a translated MoveViewPoint's view move and a translated Face's orientation, or the task records why one cannot be observed.

## Depends on
- None
