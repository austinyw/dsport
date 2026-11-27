---
type: task
title: 'Box conditions on LastTrigger'
description: 'D1RG2601 tests Exists(LastTrigger[x1.y1.x2.y2]) to pick the hole or the stench text; in GemRB it is false with the party inside the box.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/gen_ids.py, gemrb/override/svtriobj.ids, tests/scenarios/yes_no_exit.json]
tags: [translator, triggers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T06:00:00Z
---

# Box conditions on LastTrigger

## Goal
The region 26 move box should show the dialog DS picks: entering at [4896,3672] opens S0601469 ("A hole in the ground..."), not S0602B55 ("You are assaulted by a foul stench...").

**Result (2026-11-27):** done. The translation was right; GemRB only records a trigger's object as `LastTrigger` for triggers listed in `svtriobj.ids`, which the port lacked, so `Entered([ANYONE])` left it empty. `tools/gen_ids.py` now writes `gemrb/override/svtriobj.ids` (BG2's event triggers only; see [GemRB id tables](/engine/gemrb-id-tables.md)). `yes_no_exit` names S0601469 and passes; 38/38 scenarios pass (5 needed a rerun for timing flakes; the `ActionOverride failed` lines in exit_side_effects/dialog_call_loop were there before).

## Context
- Found by [harness-dialog-resref](/tasks/harness-dialog-resref.md): the run log shows `DTS0602B55` set while the scenario named S0601469.
- `D1RG2601.baf`: `Exists(LastTrigger[2352.0.6048.4704])` vs `!Exists(...)`. Probably GemRB applies the object-spec rectangle only to filtered object lists, not to the `LastTrigger` object selector (check `GameScript/Objects.cpp`, local `doc/en/Engine/Triggers.txt`). Find the GPL condition at 60@0x09bb and the native trigger that means the same (e.g. `InRegion`-style trigger or `Range`/point checks on LastTrigger).
- `yes_no_exit` names S0602B55 until this is fixed.

## Done when
`yes_no_exit` names S0601469 again and passes; all scenarios pass.
