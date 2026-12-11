---
type: task
title: 'ds2_shake still misses the ScreenShake log line about 1 gate run in 3'
description: 'The wait 1500 added by ds2-shake-log-race did not end the race: the lib runner reported PASS while the harness log check failed.'
status: draft
task_state: in-progress
parent: follow-order-flaky-under-load
priority: 3
size: S
depends_on: []
touches: [tests/scenarios, tools/lib_ticks.py]
tags: [ds2, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T02:40:00Z
---

# ds2_shake log race, residual

**Opened (agent, 2026-12-11):** from [follow-order-flaky-under-load](/tasks/follow-order-flaky-under-load.md).

## Context
- `session.py gate follow-order-flaky-under-load --build`, 3 runs of DS2 (-j4, 3 lib): runs 1 and 3 had 13/13; run 2 had 12/13 with `ds2_shake` FAIL `expect FAIL SHAKE: D2RG3801 ran ScreenShake` (lib runner, 0.7 s, ticks 53). `build/lib_ticks/runner-ds2.log` showed `RUN end ds2_shake PASS ... ticks=53` and no `screenshake` line.
- The scenario already has `{"wait": 1500}` after the `until` (fix from [ds2-shake-log-race](/tasks/ds2-shake-log-race.md); pitfalls.md "A lib-runner `log` step misses an action ..."). In 53 ticks, a 1500 ms wait may not be enough game time, or the Logger thread had not flushed.

## Approach
1. Check how the lib runner turns `wait` ms into ticks, and whether ScreenShake ran at all (debugmode 8 lines after RUN end).
2. Make the log check wait for the line itself (an `until`-style log poll in `lib_ticks.run_batch`, or a Logger drain before `RUN end`) instead of a fixed wait.

## Justification
A flaky gate scenario refuses unrelated finishes.

## Done when
`ds2_shake` passes 10 consecutive `harness.py --gate`/`--all --ds2` runs at -j4.
