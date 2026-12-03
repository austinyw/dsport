---
type: task
title: 'DS1 exits: follow handler calls as DS2 does'
description: 'exits.handler_teleport(follow=True) finds 28 more DS1 exits (handlers whose party TELEPORT sits past a branch or in a CALL_LOCAL); DS1 keeps the linear scan for now.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/ds2-teleport-regions.md]
touches: [tools/exits.py, tools/build_game.py, tools/translate/bafbuild.py]
tags: [ds1, exits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS1 exits: follow handler calls

**Opened (agent, 2026-12-03):** from [ds2-teleport-regions](/tasks/ds2-teleport-regions.md). `exits.handler_teleport(..., follow=True)` walks both IF branches and into CALL_LOCAL routines; DS2 uses it (`game == 'ds2'`). On DS1 it would add 28 exits to the 50, e.g. region 9 box (1,42,1,5) -> region 35 (GPL 80@667), region 10 box (32,1,9,1) -> 11 (GPL 80@822), region 38 boxes -> 40 (GPL 60@2491). Today those boxes are plain trigger regions whose script still teleports, so travel works; as exits they would get the exit cursor and the party gather check.

## Do
- Check a few of the 28 by hand (the first TELEPORT the walk finds may sit on a rarely taken branch).
- If they are real exits, pass `follow=True` for DS1 too and run the exit scenarios (`exit_side_effects`, `yes_no_exit`).

## Done when
DS1 uses the same exit finder as DS2, or this file says why not.
