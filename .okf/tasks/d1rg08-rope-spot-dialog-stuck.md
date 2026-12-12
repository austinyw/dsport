---
type: task
title: 'D1RG08: a dialog opened at the rope spot never ends and runs no transition actions'
description: 'The rope climb (S21083F0) cannot complete: after any reply the dialog stays in GS_DIALOG and its actions (GF093, LeaveAreaLUA to D1RG2D) never run.'
status: draft
task_state: proposed
priority: 3
size: S
parent: gap-area-object-triggers
depends_on: []
touches: []
tags: [ds1, dialog, bug]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# D1RG08 rope spot: dialog stuck

**Opened (agent, 2026-12-12):** found by [gap-area-object-triggers](/tasks/gap-area-object-triggers.md) while testing the rope's inventory Use. Justification: the rope down into D1RG2D (GPL 210) is a story path; with the dialog stuck the player cannot climb down and the game sits in dialog mode.

## Evidence (harness, DS1 build of task/gap-area-object-triggers)
- Player1 at [1760,1500] or [1680,1440] in D1RG08 (inside the rope box, cells 32-37 x 27-32), dialog S21083F0 started either by the rope's USE handler or directly (`CreateCreatureObjectOffset("D1NAR000",Player1,[0.0])` + `StartDialogOverride("S21083F0","DSNAR000")` as Player1): after "No" (plain EXIT) or "Yes" + end, `GemRB.GetGUIFlags()` stays 9 (GS_DIALOG), `GUIWORLD.ContinueWindow` stays set, `DialogChoose` = -3, and the harness reports "DT trace variable did not match" for every choice: no transition action ran (GF093 stays 1, no LeaveAreaLUA).
- The same direct start at the area's entry point ([1416,342]) ends cleanly (flags 1, ContinueWindow None).
- So something at that spot holds the dialog's end: suspects are a region (proximity/info point) under the rope whose script acts on Player1 each tick, or the narrator spawned on an unwalkable cell. Probe scenario: `tests/scenarios/item_use_rope.json` (stops at the open question).

## Done when
At the rope spot "Yes" clears GF093 and moves the party to D1RG2D; extend `item_use_rope` with the climb.
