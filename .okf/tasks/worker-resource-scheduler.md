---
type: task
title: 'Coordinate workers, builds, harness slots and verifiers through shared resource limits.'
description: 'Coordinate workers, builds, harness slots and verifiers through shared resource limits.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: L
depends_on: []
touches: [tools/resources.py, tools/workers.py, tools/worker_status.py, tools/buildslots.py, tools/buildlock.py, tools/build_game.py, tools/harness.py, tools/paths.py]
verify_none: "process scheduling only, which no harness scenario can show; checked by resources.py --selftest, workers.py --selftest and the gate's real DS1/DS2 builds and runs"
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Coordinate workers, builds, harness slots and verifiers through shared resource limits.

## Why
`tools/pool_waits.py` for the 24 h before this task: 60 build pools waited 540 min for a slot, 53 were cut to one
worker by the commit cap and 8 ran serial after 30 min. A serial DS2 Stage A takes about 48 min, one with 8 workers
about 8 ([build-pool-commit-cap](/tasks/build-pool-commit-cap.md)). Pools, GemRB runs and sessions each had their own
limit or none, and none knew what the others were about to use.

## Result (2026-12-17)
- New `tools/resources.py`: one place for the limits, memory reservations of open build pools, and a usage report
  (also at the end of `worker_status.py`). Behaviour and numbers: "Shared limits" in
  [task-workflow](/project/task-workflow.md#unattended-workers-worker-supervisor-2026-12-01).
- Builds: `build_game.build_pool` sizes and reserves in one locked step, and waits up to 20 min for another open pool
  instead of going serial at once.
- Harness: a GemRB run waits up to 5 min while under 4 GB of commit is available.
- Workers and verifiers: 10 session slots over all `workers.py`; a slot covers a task's worker, verifier and retries.
- Checked: `resources.py --selftest` (a second pool gets 3-4 workers instead of 8 while the first one's growth is
  pending, waits for it and then gets 8; a killed build and a reused pid reserve nothing), `workers.py --selftest`
  (two workers, one slot: never two sessions at once; a stop ends both waits).
- Not measured: the effect on a day with many workers. Compare `tools/pool_waits.py` with the numbers above. The
  4 GB, 8 GB and wait limits are chosen, not calibrated.
