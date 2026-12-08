---
type: task
title: 'ds2_allegiance: drop the one-PC workaround now that ship-install has the GetPC fix'
description: 'ds2_allegiance runs with party 0 only because a PC killed ahead of a living one crashed GemRB; ship-install now has the GetPC(onlyAlive) fix, so check whether the scenario can use the full party again.'
status: draft
task_state: done
verify: [ds2_allegiance]
priority: 4
size: S
parent: ship-getpc-onlyalive
touches: [tests/scenarios/ds2_allegiance.json]
tags: [ds2, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T04:30:00Z
---

# ds2_allegiance: drop the one-PC workaround

**Opened (agent, 2026-12-06):** found in [ship-getpc-onlyalive](/tasks/ship-getpc-onlyalive.md).

## Goal
`ds2_allegiance`'s `about` says it runs one PC (`"party": 0`) because "a PC killed ahead of a living one crashes GemRB until ship-getpc-onlyalive lands". It has landed (`ds2_pc_death` passes on `ship-install`). Decide whether the scenario should run the full party again (the drake then picks its target, so the expects may need to change) and update the `about` text either way.

## Done when
`ds2_allegiance`'s `about` no longer refers to the crash as pending, and the scenario passes (or fails only for its known reason on main).

## Result (2026-12-08)
`ds2_allegiance` runs the full party again: `"party": 0` is dropped, and the `about` says why it was there and that the workaround is gone. With four PCs the drake picks its target, so the until/expect "a drake hurt Player1" is now "a drake hurt a PC" (`OR(4)` of `HPPercentLT(Player1..4,100)`). Passed 3/3 in a row (`party=4`, 10/10 expects each, 17-18 s), with no crash.
