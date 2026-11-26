---
type: pattern
title: "Arena opening"
description: "The arena gate stage machine and the announcer's opening dialog in D1RG2A."
status: draft
tags: [arena, scenario, stage-machine]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-063e0df07b1d35ca783acaad92e75817828b5b41
    resource: git:063e0df07b1d35ca783acaad92e75817828b5b41
    last_modified: 2026-11-24T02:39:17Z
  - id: git-fa22e60f895f403270db61a4e5cccd0b94f53281
    resource: git:fa22e60f895f403270db61a4e5cccd0b94f53281
    last_modified: 2026-11-24T03:54:53Z
---

# Arena opening

The arena gate runs as a stage machine on stage globals, opened by the Announcer's dialog (S002E051) started from a script ([Dialog translation](/translation/dialog-translation.md)). Stage 1 waits until the party has left the pen (a [party position check](/translation/party-position-checks.md); gate flag gflag[5] closes), then stage 2 runs. Scenario `arena_opening` starts the party in the pen at (1416,312); `area_init` clicks through the opening before its checks ([Play-test harness](/testing/play-test-harness.md)). The game starts in the pen ([New game start](/gameplay/new-game-start.md)). The pen gate 2059 is an ARE door `DR2059` (closed and locked at load): MAS 42 and GPL 2 work it with TOGGLE_STATE + BLOCK/UNBLOCK_CELL, translated to CloseDoor/Lock and Unlock/OpenDoor ([Translator internals](/translation/translator-internals.md)); `arena_opening` checks it closed during the speech, open in stage 1, closed behind the party.
