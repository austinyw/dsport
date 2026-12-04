---
type: task
title: 'arena_opening and party_member_vanishes: UNTIL GN003 = 2 still times out, even at -j4'
description: 'The stage-2 until (whole party out of the pen) times out about once in six full runs at any -j from 4 to 12; the earlier fixes lengthened waits but it is not a load flake.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/arena_opening.json, tests/scenarios/party_member_vanishes.json]
tags: [harness, flaky, arena]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T14:30:00Z
---

# arena stage-2 until still flaky

**Opened (agent, 2026-12-04):** from [harness-instance-cap](/tasks/harness-instance-cap.md)'s calibration.

## Context
- In 15 full DS1 runs under the GemRB cap (table in [harness instance cap](/testing/harness-instance-cap.md)) `UNTIL timeout: Global("GN003","GLOBAL",2)` failed and passed on rerun 5 times: party_member_vanishes at -j4 (machine otherwise idle), arena_opening twice at -j12, once at -j16, once at -j8 with a build running. With N = 4 also failing, more time is not the fix.
- [party-member-vanishes-flaky](/tasks/party-member-vanishes-flaky.md) and [arena-opening-flaky](/tasks/arena-opening-flaky.md) (done) raised the GN003 until to 45 s; [arena-opening-celgor-swing-flaky](/tasks/arena-opening-celgor-swing-flaky.md) is a different expect.

## Approach
Run both scenarios in a loop (`harness.py arena_opening party_member_vanishes -j2`, 10 times) until one fails; in its events.jsonl see where the party stands when the until expires: someone left in the pen (a move that did not finish, a blocked path), or GN003 set by a script that did not run. Fix the step, not the wait.

## Done when
Ten paired runs with no GN003 until timeout.
