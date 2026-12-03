---
type: task
title: 'Harness "do" with who 0: run on the area even with a door, container or info point hovered'
description: 'DSHarness drops the hovered actor before GemRB.ExecuteString(action, 0), but GameControl''s overMe (door, container, info point under the mouse) still takes the action; GUIScript has no call to clear it or to name the area as Sender.'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [testing, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T13:40:00Z
---

# Harness "do" with who 0: run on the area even with a door, container or info point hovered

## Goal
`{"do": ..., "who": 0}` runs with the area as Sender whatever is under the mouse.

## Context
- Follow-up of [harness-who0-hover-object](/tasks/harness-who0-hover-object.md): `GameControl::GetHoverObject` returns the hovered actor, else `overMe` (door, container or info point). The harness clears the actor with `GemRB.GameControlLocateActor(-1)`; `overMe` is only reset by mouse motion or a map change. See "`who: 0` and the mouse" in [Scenario format](/testing/scenario-format.md).
- No scenario is known to hit it today: the driver rests the mouse on the window centre, and a `who: 0` step after a `click` on a door or info point would be the risky case.
- Options: without an engine change, have the driver move the mouse to a spot over no object before such a step (e.g. a corner of the game window over the area's edge, or onto a GUI window); or an engine change (a GUIScript call that takes the area explicitly, e.g. a slot value meaning "the area"), which follows the upstream PR rules ([gemrb-upstream-mrs](/reference/gemrb-upstream-mrs.md)).

## Done when
A scenario hovers a door or info point (a `click` on it, then a `who: 0` action whose Sender is observable, like `SetGlobal(...,"LOCALS",1)` read back on the area) and the action runs on the area.

## Depends on
- None
