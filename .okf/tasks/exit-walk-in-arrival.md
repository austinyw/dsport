---
type: task
title: 'DS exits: no walk-in prompt for a party that arrives inside an exit box'
description: 'Walk-in exit regions fire on Entered(Player1), which GemRB also raises when the party arrives (TELEPORT, loaded save) inside the box. DS fires move triggers per step, so an arrival does not fire. Suppress the arrival case.'
status: draft
task_state: proposed
parent: ds-exit-walk-in-build
priority: 4
size: M
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [ds1, ds2, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
---

# DS exits: no walk-in prompt for a party that arrives inside an exit box

**Opened (agent, 2026-12-18):** from [ds-exit-walk-in-build](/tasks/ds-exit-walk-in-build.md). 3 DS1 and 4 DS2 `Exxx_yyy` entrances lie inside exit boxes (D1RG12 Exit0, D1RG26 Exit1 = the hole, D1RG29 Exit0; D20106 Exit2, D23904 Exit0, D2RG01 Exit2, D2RG39 Exit0). A party that lands there gets the exit prompt at once, and an exit without a prompt would send it straight back.

**Tried, did not work (2026-12-18):** timers armed from the walk-in region's own script (`IsOverMe(Player1)` sets "inside", `!IsOverMe(Player1)` sets "outside", the handler needs "was outside just now"). With them no walk-in fired: the "inside" timer kept running while Player1 stood outside the box, so either `IsOverMe(Player1)` matched another actor or a sibling box. Facts found on the way: object rects are ignored in non-actor scripts ([rect-checks-in-area-scripts](/tasks/rect-checks-in-area-scripts.md)); queued triggers stay until a pass runs a block without `Continue()`; scripts run every 16 ticks.

**Possible approach (not tried):** set an arrival timer where the party arrives (the area init's start tail, or the `LeaveAreaLUA` sites) and require it to have run out; take the queued arrival `Entered` with a final non-Continue block.

## Done when
A scenario starting inside D1RG26's hole box gets no prompt until the party walks out and back in.
