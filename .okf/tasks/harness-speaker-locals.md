---
type: task
title: 'Harness: predict dialog pages with the speaker''s LOCALS'
description: 'The harness evaluates state triggers in the area context, so Global(..,"LOCALS",..) reads the area''s locals, not the speaker''s; a LOCALS-gated page is mispredicted and fails as a trace var mismatch.'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, testing, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:20:00Z
---

# Harness: predict dialog pages with the speaker's LOCALS

## Goal
A scenario can talk to an NPC whose dialog tests its own LOCALS (e.g. `DSMIND`, [mind-field-read](/tasks/mind-field-read.md)) without mirroring the value on the area by hand.

## Context
- [Play-test harness](/testing/play-test-harness.md) "Speaker LOCALS in page predictions": `DSHarness.Eval` uses `GemRB.EvaluateString` (area context only, `GUIScript.cpp`). `GemRB.CheckVar(name, "LOCALS")` reads `gc->GetLastActor()` (the actor last under the mouse), else the area: maybe usable if the talk step makes the speaker the last actor, or rewrite `Global("X","LOCALS",n)` in `Eval` to a read of the speaker's variable some other way.
- `tests/scenarios/mind_field_read.json` uses the workaround (sets the area's DSMIND too); drop it once this works.

## Done when
`mind_field_read` passes without the area `SetGlobal("DSMIND","LOCALS",..)` steps.
