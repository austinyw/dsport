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
