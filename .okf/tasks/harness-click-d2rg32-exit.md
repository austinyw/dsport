---
type: task
title: 'Harness: a ground click below the D2RG32 gate runs the exit'
description: 'Find why a harness ground click from below D2RG32''s south gate runs the travel region Exit1''s script (an exit click) on main''s game, and whether a player''s click does the same.'
status: draft
task_state: proposed
parent: ds-exit-walk-in-build
priority: 4
size: S
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [ds2, harness, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
---

# Harness: a ground click below the D2RG32 gate runs the exit

**Opened (agent, 2026-12-18)** from [ds-exit-walk-in-build](/tasks/ds-exit-walk-in-build.md).

**What:** with the party at 3576,4700 in D2RG32 (just below the south gate's travel region Exit1, box 3360-3840 x 4608-4656), a scenario `click` on the ground north of the gate (3576,4482 or 3000,4400, with or without `"aim_hover": "topleft"`) makes GemRB run Exit1's script: `--debugmode 8` shows 'Sender exit1' and the party's RunToPoint, and the gate's closed-gate message S137C276 opens on main's game, which has no walk-in regions. events.jsonl reports the click at the ground point ("raw" 3576,4482). An exit takes the travel region only for an actor with `IF_USEEXIT` and `lastExit` set (`Actor::UseExit`, from an exit click in `GameControl::PerformSelectedAction`, `overMe` an ST_TRAVEL region), so GameControl apparently saw Exit1 under the mouse at the button press. A party `move` (MoveToPoint) across the same box does not run Exit1 (live game and harness).

**Why:** a scenario's ground click near an exit may silently be an exit click, so a test can pass for the wrong reason (it did here, until `--prove` showed main passing too). If a player's click from the same spot does the same, a click away from a gate the party stands next to leaves the area.

**Possible approach (not tried):** log `overMe` / the cursor at the button press (a DSHarness py step reading `GemRB.GetGameControl...`, or the debugmode cursor dump), and compare the window-centre game point before and after the aim's view scroll; check whether the view clamp at the map's bottom edge (map 4736 tall, lowest centre 4616) leaves the mouse over the box when the button goes down.

## Done when
The cause is known and written into pitfalls.md or gemrb-facts.md; if it is a harness fault, a scenario `click` from 3576,4700 to 3576,4482 on main's D2RG32 opens no gate dialog.
