---
type: task
title: 'TOGGLE_STATE on non-door objects (REQUEST 5)'
description: 'Translate REQUEST 5 on objects that are no toggle door (levers, fountains, ...): switch their second SCMD state and picture.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/driver.py, tools/actors.py, tools/doors.py, tools/rgn2area.py, tests/scenarios/toggle_scenery.json]
tags: [translator, objects]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T01:00:00Z
---

# TOGGLE_STATE on non-door objects (REQUEST 5)

## Goal
The 129 TOGGLE_STATE TODOs on objects that are no ARE toggle door show the object's other state.

**Result (2026-11-27):** toggled scenery becomes hidden ARE doors whose tiles show the two resting frames; REQUEST 5 sets `TQ<oid>` and the area script toggles by `OpenState` ([Translator internals](/translation/translator-internals.md), "Toggled scenery"). TODOs 73 → 17 (10 computed objects, 62/1358/1108 placed several times in one region, 2537/2257/1308/1252 with one picture). Native ARE animations were not used: the port writes none yet, and a door gives the state test (`OpenState`) and persistence for free; the cost is no in-between animation and a still frame for looping ones. Scenario `toggle_scenery` (the geyser steam 1635 in region 06).

## Context
- Split off [Remaining REQUEST codes](/tasks/request-codes.md); toggle doors are done ([Translator internals](/translation/translator-internals.md), Doors).
- dsun-exe-reference REQUEST table, code 5: toggle object flag 0x40 and play the `SCMD` sequence at header byte 0x44 (or slot 0 when switching back). `tools/doors.py` `_frames` already reads both resting frames for toggle doors.
- Targets (2026-11-27): name(-2002) ×17, gname[8] ×12, NUMTONAME(lnum[0]) ×12, 1611, 1610 ×8, 281, 1646 ×7, 1332 ×5, 1293, 1292, 1277 ×4, others fewer. Find out what each is (actor, info point, scenery) and whether scripts test the 0x40 flag afterwards.

## Approach
Native first: for an actor, a second animation cycle and a state switch (e.g. a CRE whose BAM holds both states, switched by `PlaySequence`/`SetAnimState`, or a TRANSFORM-like swap to a second CRE); for scenery, ARE animations toggled with `AmbientActivate`. Record the flag in a global if scripts read it.

## Done when
The TOGGLE_STATE TODOs drop to computed objects; a scenario shows an object switch state.

## Depends on
- Nothing: this task can start now.
