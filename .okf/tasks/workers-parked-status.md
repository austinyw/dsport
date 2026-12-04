---
type: task
title: 'Workers: a PARKED outcome, and a backoff that sees the stop file at once'
description: 'A worker that saves and quits on work/workers.stop is logged FAILED or ERROR, and a failed run backs off 15-60 min with the stop file read only after the sleep. Add a parked outcome, back off 1 min then 15 min, and let every wait end as soon as the stop file appears.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/workers.py, tools/hooks/claude_guard.py, .okf/project/task-workflow.md, .okf/tasks/worker-park-on-stop.md]
tags: [workers, workflow, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:10:00Z
---

# Workers: PARKED outcome and a stop-aware backoff

## Goal
User request (2026-12-04, after stopping 8 workers): "the backoff sleep should check instantly and then move to 1 min, 15 mins. there should be a parked status."

**Result (2026-12-04):** `workers.py` logs `PARKED` / `PARKED?` (not failures), backs off 1 then 15 min, and every wait ends within 5 s of `workers.stop`; checked with fake session results (7 label cases), the backoff table and a nap that returned ~1 s after the stop file appeared; guard selftest ok.

## Context
- The guard (worker-park-on-stop step 2, d29890f) makes a worker save WIP and end once `work/workers.stop` exists; summary.log then said `FAILED` (w1, w2, w4, w7) or, for a session killed after its result, `ERROR` (w5).
- `workers.py` backed off `idle * 2^(n-1)` minutes (15, 30, 60) after a failed run and read the stop file only after the whole sleep: w5's loop sat 15 min after the stop.

## Approach
- `nap(seconds)`: sleep in 5 s steps, return early when the stop file exists; used for the backoff, the idle wait and the 5-hour-limit wait.
- Backoff: 1 min after the first failed run in a row, 15 min after each further one (`BACKOFF_MIN`).
- `outcome: parked` in the worker prompt's closing lines, and the guard's stop message tells the session to report it; `workers.py` logs `PARKED`, and a session that ended with an error or no summary while the stop file exists is logged `PARKED?` (stopped by the stop request, check its SESSION.md). Neither counts as a failure.

## Done when
`workers.py` selftest-free checks: a fake result with `outcome: parked` logs PARKED; a backoff nap returns within 5 s of creating the stop file; guard selftest passes.
