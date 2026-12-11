---
type: task
title: 'Suite: follow_order times out on FTNEAR under harness.py --all -j4'
description: 'Mow does not reach the party within the UNTIL timeout when the full suite runs in parallel; the scenario passes alone.'
status: draft
task_state: open
parent: gap-teleport-return-cross-area
priority: 2
size: S
depends_on: []
touches: [tests/scenarios]
tags: [suite-fix, ds1, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T22:15:00Z
---

# follow_order flaky under load

**Opened (agent, 2026-12-10):** from [gap-teleport-return-cross-area](/tasks/gap-teleport-return-cross-area.md).

## Context
- `harness.py --all` (-j4, 188 DS1 scenarios) on the gap-teleport-return-cross-area branch: `follow_order` failed both its run and its rerun: `UNTIL timeout: Global("FTNEAR","GLOBAL",1)`, expect "Mow walked up to the party" FAIL (2/3 expects). Runs in that worktree's `build/harness/runs/20261210-215849-follow_order` and `20261210-221010-follow_order`.
- `harness.py follow_order` alone right after: pass (rc 0). That branch does not touch FOLLOW or Mow (DS25, D1RG27); it changes storage TELEPORTs only.

## Approach
1. Compare the failing runs' logs with a passing one: how far Mow got, and the game ticks at the timeout.
2. If it is only slower walking under CPU load, give the UNTIL a tick-based wait or a larger timeout with a reason; if Mow stops following, find why.

## Justification
A flaky suite scenario blocks the finish gate for unrelated tasks.

## Done when
`follow_order` passes in three consecutive `harness.py --all` runs.
