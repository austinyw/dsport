---
type: task
title: 'DS exits: travel when the party walks in, as in the original'
description: 'GemRB travel regions only fire for an actor ordered to use the exit (a click), so walking onto a DS exit does nothing. Decide whether to match the original (walk-in starts the exit handler), e.g. a party-only proximity trigger over each exit polygon that runs the same handler, and build it with a walk-in scenario.'
status: draft
task_state: proposed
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

## Done when
The user has confirmed the original walk-in behaviour, and either a scenario walks the party (`move`, no click) into a DS1 and a DS2 exit and gets the exit prompt, with the click scenarios still passing, or the task records why it was not built.
