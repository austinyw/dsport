---
type: task
title: 'GPL 56 not-in-sight handler: translate its GET_LOS exit'
description: 'GPL 56@0x0605 (the catch-up handler a follower like Mow arms with TL<oid> = 3) leaves out its `GET_LOS(gname[5], gname[6], 10) == 0` exit, so its x-column blocks match on every pass while the follower is out of range 18.'
status: draft
task_state: open
parent: follow-order-flaky-under-load
priority: 3
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py]
tags: [ds1, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T23:00:00Z
---

# GPL 56 not-in-sight handler: its GET_LOS exit

**Opened (agent, 2026-12-10):** from [follow-order-flaky-under-load](/tasks/follow-order-flaky-under-load.md).

## Context
- `extract/ds1/gpl/gpl056.gpl` 0x0605: exit when `RANGE(gname[5], gname[6]) < 7`, exit when `GET_LOS(gname[5], gname[6], 10) == 0`, then per x column of `GETXY(gname[6])` pick an object (`lnum[2] = NAMETONUM(name(-2097))` ...) and, if its special 0x2c bit 1 is set, act on it (the bodies are skipped).
- In DS25.baf (Mow, D1RG27) the GET_LOS test and the bodies are `// TODO ... body skipped`, and one path is left out ("condition too big for CNF"). What is left is ~25 blocks that only set `L056N02` and match on every pass. They no longer block FOLLOW (follow_blocks now comes first), but they still keep every later DS25 block from running while he is out of sight, and they do nothing useful.
- **Update (gap-cond-get-los, 2026-12-12):** `GET_LOS` now translates (`core.get_los_formula`: `See` + `Range`), so DS25.baf has no GET_LOS TODO left (22 before) and the exit is in the block guards. Still skipped: the 31 x-column bodies, `comparison (((special, 44).0 & 1) > 0)` (the object's special 0x2c bit 1).

## Approach
1. Read what GPL 56's per-column bodies do (doors or teleports to help the follower catch up?), and which DS objects call it (`TL<oid> = 3` sites).
2. Translate `GET_LOS(a, b, r) == 0` (a `See`/`Range` pair, as other GET_LOS sites do) and the bodies, or drop the bookkeeping-only blocks when the bodies stay untranslatable.

## Justification
A handler that matches on every pass without doing anything starves the follower's later handlers, and the original catch-up behaviour is missing.

## Done when
DS25.baf has no GPL 56 block that matches on every pass while it does nothing, and a scenario shows the catch-up action (or the reason it cannot be built is recorded).
