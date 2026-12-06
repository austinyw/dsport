---
type: task
title: 'DS2: ds2_death_give and ds2_journal_end hang after LeaveAreaLUA to D2RG44 (main baseline too)'
description: 'On 2026-12-06 both scenarios time out or end with "no done event (crash? exit code 1)" right after LeaveAreaLUA("D2RG44",...), in main''s baseline (03:08, 03:13) and in two worktrees; ds2_journal_end passed on main at 2026-12-05 22:49.'
status: draft
task_state: open
parent: harness-aim-real-cursor
priority: 2
size: M
depends_on: []
touches: []
tags: [ds2, suite-fix]
verify: [ds2_death_give, ds2_journal_end]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T04:00:00Z
---

# DS2: ds2_death_give and ds2_journal_end hang after travelling to D2RG44

**Opened (agent, 2026-12-06):** found in the DS2 suite of harness-aim-real-cursor (a harness-only change; no click is involved in either failure).

## What happened
- `harness.py --all --ds2` on 6702106c + harness-aim-real-cursor: 18/20. `ds2_death_give` failed twice (282 s, "no done event (crash? exit code 1)" / "timeout"), and `ds2_journal_end` failed twice (380 s / 402 s, timeout). Both reports end on `do LeaveAreaLUA("D2RG44","",[4008.1320],0)`.
- Main checkout's runs `build/harness/runs/20261206-030802-ds2_death_give`, `20261206-031333-ds2_journal_end` (the baseline `session.py start` made) and worktree upstream-dualclass-lookup-guards fail the same way. `ds2_journal_end` passed on main at 2026-12-05 22:49, 23:07 and 2026-12-06 01:40.
- run.log ends while the area loads (`AREImporter Loading wallgroups`, `Couldn't find 'fatigmod.2da'` x3 in this worktree; creature `.cre` / `.bcs` lookups on main): GemRB stalls loading or running D2RG44.

## Done when
- Both scenarios pass in `harness.py --all --ds2` on main, with the cause named here.
