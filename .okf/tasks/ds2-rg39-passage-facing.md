---
type: task
title: 'DS2: D2RG39 Old Digs passage down to D2RG3A skipped (facing test, GPL 269@0x01b4)'
description: 'The D2RG39 move box D2RG390B (GPL 269@0x0187, "The passage descends into the dark. Go down?") tests the walker facing == 0/1/2/6/7; the box is a mid-map wide strip (N/S), so `== 0` is mixed and the whole body, TELEPORT(32766, 58, 0, 0) included, stays TODO.'
status: draft
task_state: in-progress
parent: ds2-rg3a-unreachable
priority: 3
size: S
depends_on: [/tasks/ds2-rg3a-unreachable.md]
touches: [tools/translate/bafbuild.py, tools/translate/core.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2: D2RG39 passage down to D2RG3A skipped (facing test)

**Opened (agent, 2026-12-06):** from [ds2-rg3a-unreachable](/tasks/ds2-rg3a-unreachable.md). GPL 269@0x0187 (move box `CREATE_MOVE_BOX_TRIGGER(6, 77, 2, 1, 391, 269, 0)` from MAS 57@0x03e6 and GPL 272@0x015a; area D2RG39 `Exit0`, poly 288-384 x 3696-3744, script D2RG390B) runs `CALL_LOCAL(@01fc)` when `obj_special(0x25).32` is 0, 1, 7, 2 or 6, i.e. every facing except south. @01fc asks "The passage descends into the dark. Go down?" and on yes stores NPCs, plays the Dregoth line (REQUEST 39) and TELEPORTs the party to region 58 (D2RG3A). `bafbuild.walk_in_facing` gives this wide mid-map strip {0, 4}, so `== 0` holds for one of the two and D2RG390B keeps only `// TODO GPL269@0x01b4 IF(442) -- condition: walker facing`.

D2RG3A is reachable anyway through Winchester's tunnel (GPL 82@0x0dba, fixed in the parent), but this is the normal way down.

## Do
- Decide the box's facing test at runtime or with a narrower stand-in (it is part of [ds2-walker-facing-rest](/tasks/ds2-walker-facing-rest.md)'s list; it was missing there). The body is a yes/no prompt, so firing it for a south walk too only costs an extra question when leaving the passage.
- A scenario: enter the box in D2RG39, answer Yes, land in D2RG3A.

## Done when
D2RG390B has a LeaveAreaLUA to D2RG3A behind the yes answer, and a scenario passes.
