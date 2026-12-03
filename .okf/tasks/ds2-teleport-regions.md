---
type: task
title: 'DS2 travel: TELEPORT to another region and the few exits'
description: 'The DS2 build has 14 exits for 19 areas and 515 TODO lines "TELEPORT to region N": DS2 moves between regions by script; translate those into area transitions.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/translate/actions.py, tools/exits.py, tools/build_game.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 travel between regions

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). `exits.region_exits` finds only 14 exits in the 19 DS2 areas (DS1: 50 in 32), and the translator leaves 515 `TELEPORT to region N` lines as TODO (e.g. D2RG01.baf GPL48@0x0139 `TELEPORT(name(-133), 255, 20, 20, 1)`; region 255 is the scratch region, as in DS1).

## Do
- Read how DS2's region travel works (move-box handlers that TELEPORT the party to another region, vs DS1's travel boxes that `exits.py` reads).
- Translate a party TELEPORT to another built region into a GemRB area move (LeaveAreaLUA / an ARE exit), with an entrance at the target cell; keep 255 as "remove from play".
- A scenario walking from the start area (D2RG32) to a neighbour.

## Done when
Every DS2 region the GPL travels between is reachable in the built game, proven by a scenario.
