---
type: task
title: 'ds2_death_give and ds2_journal_end time out while D2RG44 loads on a busy machine'
description: 'Both DS2 scenarios stall entering D2RG44 past their scenario timeout (240 s / 360 s) whenever several workers run GemRB at once; main and other worktrees fail the same way, so the suite gate blocks unrelated branches.'
status: draft
task_state: rejected
priority: 2
size: S
parent: /tasks/drmtxt2-override-remove.md
touches: [tests/scenarios/ds2_death_give.json, tests/scenarios/ds2_journal_end.json]
tags: [suite-fix, harness, ds2, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T03:40:00Z
---

# ds2_death_give and ds2_journal_end time out while D2RG44 loads on a busy machine

## Goal
Both scenarios pass on a machine where other workers are running GemRB at the same time, or fail fast with a clear reason.

## Context (2026-12-06, drmtxt2-override-remove)
- Unloaded, `ds2_death_give` passes in 183 s against its 240 s scenario timeout (main runs 20261205-230525, 20261206-013845). Most of that time is spent entering D2RG44 (`LeaveAreaLUA("D2RG44",...)`, then the area's large BCS files are parsed byte by byte, see the reference's "BCS loading is byte-wise").
- From about 02:35, with 8 `gemrb.exe` from other workers running, every run stalls after `AREImporter: Loading actors` (last log line `Found 'DS429.bcs'`) and ends at 282 s with `no done event (crash? exit code 1)`, `expects 0/0`: main's checkout (runs 030802, 031928, which still ship drmtxt2.2da), worktrees `upstream-dualclass-lookup-guards` (4 runs) and `spell-area-line-centred` (1 of 2), and drmtxt2-override-remove (with and without an empty `drmtxt2.2da` in `build/ds2/override`).
- `ds2_journal_end` fails the same way: all 8 expects pass, then 402 s, `no done event`, against its 360 s timeout (two runs in -j4 and -j2 suites).
- So a game change is not what makes them fail. The suite gate then refuses every branch that runs DS2 while workers are busy.

## Approach
- Measure where the time goes entering D2RG44 under load (run.log has no timestamps; add them or use the harness's event times), then either give these scenarios a larger timeout or shorten the setup (start in D2RG44 rather than walking there from D2RG32, if the scenario allows).
- Check whether the harness reports a scenario timeout as `crash? exit code 1`; if it does, make it say `timeout` (ds2_ward_door, also a scenario timeout, does report `end: timeout`).

## Done when
`harness.py --all --ds2` passes both scenarios while 3+ other GemRB suites run, and a scenario timeout is reported as a timeout.

**Rejected as a duplicate (user, 2026-12-07):** [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md) already holds this task's evidence (its "Merged in" section quotes this context) and its goal (DS2 scenarios pass at the slot cap, a timeout reported as a timeout).
