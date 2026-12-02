---
type: architecture
title: "New game start"
description: "DS1 new games begin at original pixel (488,152) in region 42, inside the arena pen."
status: draft
tags: [start, build, arena]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-fa22e60f895f403270db61a4e5cccd0b94f53281
    resource: git:fa22e60f895f403270db61a4e5cccd0b94f53281
    last_modified: 2026-11-24T03:54:53Z
---

# New game start

`build_game.py` applies `START_PX = (488, 152)` to the DS1 new-game start when region 42 is the start, so the party begins in the pen where the [Arena opening](/gameplay/arena-opening.md) plays. The harness travels to scenario start points with `LeaveAreaLUA` ([Play-test harness](/testing/play-test-harness.md)).

## Party slots on walkable cells (2026-12-02, [party-member-vanishes](/tasks/party-member-vanishes.md))
DS1 places one party icon; GemRB places each member at its `startpos.2da` slot. (488,152) maps to area (1416,312), which lies on search-map value 2 (blocked, see-through: the pen's tunnel mouth). With the old fixed offsets (±40 px, +36 px), Players 1-3 started on blocked cells. GemRB leaves an actor where it was placed, and a member on a blocked cell never moves: it ignores move orders and never walks out with the party. The user reported this as a member who "vanished": the camera followed the rest of the party away. It also stalled the arena's stage 1, which waits until nobody is left in the pen. `build_game.start_slots` now moves each formation point to the nearest walkable cell (SR 1 or 3) at least 32 px from the earlier slots. In D1RG2A the slots are (1416,342), (1432,378), (1400,378), (1368,390), (1464,390) and (1336,390), all inside the pen. Scenario: `party_member_vanishes` (pregen party 3: four members stay present, walk, and all leave the pen).

To read an actor's position from a harness `py` step, run `GemRB.ExecuteString('SaveObjectLocation("GLOBAL<var>","",PlayerN)', N)` (the member saves its own position) and read it in a later step with `GemRB.GetGameVar('<var>')`, packed as (y << 16) | x. The engine names the variable by its first string only. The action waits in the member's queue: it runs only after a move has finished and never during a dialog, so read positions after the member has arrived. Running it on the area (`0`) lags by several seconds. Also order a party move only once stage 1 has opened the gate. A move ordered while the gate is closed stops short and is not retried.
