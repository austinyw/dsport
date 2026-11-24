---
type: architecture
title: "Movement run mode"
description: "The game starts in Always Run (jog); GOXY maps to MoveToPoint."
status: draft
tags: [movement, run, ui]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-841ddc15a907cf6cb32c00f4fc173ba775c5c456
    resource: git:841ddc15a907cf6cb32c00f4fc173ba775c5c456
    last_modified: 2026-11-24T04:15:17Z
---

# Movement run mode

Walking is too slow in this game ([idea](/ideas/jog-by-default.md)), so `Game.EnterGame` sets Always Run to 1. GemRB's run mode needs `RunToPoint` in `action.ids` or it logs an invalid action ([GemRB id tables](/engine/gemrb-id-tables.md)). GOXY translates to `MoveToPoint` ([GPL script translation](/translation/gpl-script-translation.md)). A walk/jog toggle is still open ([Walk/jog toggle](/tasks/walk-jog-toggle.md)).
