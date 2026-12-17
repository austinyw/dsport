---
type: task
title: 'DS exits: travel when the party walks in, as in the original'
description: 'GemRB travel regions only fire for an actor ordered to use the exit (a click), so walking onto a DS exit does nothing. Decide whether to match the original (walk-in starts the exit handler), e.g. a party-only proximity trigger over each exit polygon that runs the same handler, and build it with a walk-in scenario.'
status: draft
task_state: done
parent: ds2-exit-walk-in
priority: 4
size: M
touches: [tools/rgn2area.py, tools/translate/bafbuild.py, tests/scenarios]
tags: [ds1, ds2, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-13T00:00:00Z
---

# DS exits: travel when the party walks in, as in the original

**Opened (agent, 2026-12-13):** from [ds2-exit-walk-in](/tasks/ds2-exit-walk-in.md), which found GemRB cannot take a travel region on a plain walk: `Actor::CannotPassEntrance` needs the `UseExit` order that only an exit click (or `MoveToObject`) gives (gemrb-facts, "Walking into an exit never travels"). The parent task assumed that in the original Dark Sun the party travels by walking onto an exit. Nobody has checked that against the original game yet: the user should confirm it first.

**Why:** if the original game works that way, a player who walks along a map edge expects the exit prompt and gets nothing, so the exit is easy to miss.

**Possible approach (not tried):** keep the travel region for the click and the cursor, and add an ST_PROXIMITY trigger over the same polygon, flagged party-only, whose script runs the same exit handler with a once-per-entry guard. Risks: the handler can run twice (click + proximity), it fires while the party is only passing through, and traps logic (`SetInTrap`) applies to it. Check the touches paths (the area converter and bafbuild exit handlers) before claiming.

## Question for the user

**In the original game, does the exit prompt / area change start when the party simply walks onto the exit, and should the port do the same?**

One-minute check in DOSBox (DS2, new game): the party starts just above the map's bottom edge. Left-click with the Walk icon on the ground at the bottom edge below it, about 8-15 tiles wide around the start position, and see whether the exit starts without any special exit cursor or click. Then answer one of:

1. **Yes, match it** (recommended): promote [ds-exit-walk-in-build](/tasks/ds-exit-walk-in-build.md).
2. **Yes, but keep click only** (the Infinity Engine way): reject that task; add the choice to `.okf/decisions/port-decisions.md`.
3. **No, the original does not do it**: reject that task.

## Evidence so far (agent, 2026-12-17)

Read from the data and our code; the original game was not run.

- The files point to "yes". A DS exit has no type of its own: `tools/exits.py` makes exits out of ordinary `CREATE_MOVE_TILE_TRIGGER` / `CREATE_MOVE_BOX_TRIGGER` registrations whose handler TELEPORTs the party to another region. The other move triggers, which become proximity regions, come from the same list (`b.moves` in `bafbuild.py`), and DS fires those per step ([Translator internals](/translation/translator-internals.md), "Move triggers"). So the exit click is something the port added by choosing ARE travel regions.
- The DS1 manual's Walk section (text search, not a full read) only says to left-click where the party should walk. A search of both manuals for exit/edge/travel wording found no separate exit command.
- Size: 78 travel regions in the DS1 area sources, 125 in DS2.
- The DS2 check above uses D2RG32: the party starts at (3576, 4482) and `Exit1` is the box (3360, 4608)-(3840, 4656), right below it.

Nothing was built: the task asks for the user's confirmation first.

## Done when
The user has answered the question above and the answer is recorded here. The build and its walk-in scenarios are [ds-exit-walk-in-build](/tasks/ds-exit-walk-in-build.md).

## Result
- Done (2026-12-17): the user confirmed from the original DS2: walking into an exit normally asks whether you want to leave (yes/no). So the port matches it, and [ds-exit-walk-in-build](/tasks/ds-exit-walk-in-build.md) is open.
- The exit suggested above for the check is a special case (user): there the game says the city gates are closed, until a nearby NPC tells the party they can travel through.
