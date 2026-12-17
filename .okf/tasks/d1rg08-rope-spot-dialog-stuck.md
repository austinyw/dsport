---
type: task
title: 'D1RG08: a dialog opened at the rope spot never ends and runs no transition actions'
description: 'The rope climb (S21083F0) cannot complete: after any reply the dialog stays in GS_DIALOG and its actions (GF093, LeaveAreaLUA to D1RG2D) never run.'
status: draft
task_state: done
priority: 3
size: S
parent: gap-area-object-triggers
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios/item_use_rope.json, tests/scenarios/d1rg08_left_prisoners_quiet.json]
tags: [ds1, dialog, bug]
verify: [item_use_rope, d1rg08_left_prisoners_quiet]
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

## Findings (2026-12-12)
Two separate causes, neither in the rope dialog itself:
1. **Scenario race (the evidence above).** The `jump` to [1760,1500] puts Player1 in range 21 of the slavers (DS71 INLOS, TL71 = 1), whose scene S207C5A4 ("Krarsh -- I told you not to hit them so hard!") starts in the same moment as the rope's question; the harness then answered the wrong dialog (trace var mismatch, GS_DIALOG left on). The probe's first Use at the entry point also left S210C0B8 ("You aren't standing in a place...") unanswered. Walking players see the scene long before the rope. `item_use_rope` now answers S210C0B8, plays the scene, then climbs: 'Yes' runs its actions and the party lands in D1RG2D.
2. **Real bug: a dialog follows the party down.** In 2 of 3 runs (`build/probe_rope4`) GS_DIALOG came back on right after arriving in D1RG2D: `run.log` loads `s2072f81.dlg` after the `MoveBetweenAreas` lines. That is DS95's NOTINLOS handler ("In the distance, you hear the magera moving off.", TL95 = 2 after the scene): Player1 leaves first, GemRB keeps running D1RG08 while Player2-4 are still there, and `!See(Player1)` / `!Range(Player1,75)` hold for a Player1 in another area. Fix: `bafbuild.dispatch_guard` adds `InMyArea(Player1)` to every NOTINLOS dispatch block (DS runs sight scripts on the party's map only). New scenario `d1rg08_left_prisoners_quiet` sends Player1 alone to D1RG2D (Player2 stays, so the race is certain) and checks that no dialog opens and GF715 stays 0.

**Result:** done. The rope climb works (GF093 = 0, party in D1RG2D, no dialog left open); NOTINLOS handlers no longer fire for a PC on another map. Notes added to `.okf/translation/object-triggers.md` and `pitfalls.md` (jump into a sight range).
