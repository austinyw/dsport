---
type: task
title: 'Stage B times a day after it stopped taking a pool slot'
description: 'Check build_times.py a day after stage-b-no-pool-slot merged: Stage B pool-wait near 0, median under 60 s (DS1) / 40 s (DS2). If commit memory often forces it serial, decide whether Stage B may book less than the 16 GB reserve.'
status: draft
task_state: open
parent: stage-b-no-pool-slot
priority: 3
wait_runs: 30
wait_since: '2026-12-18 09:48:27'
size: S
depends_on: [/tasks/stage-b-no-pool-slot.md]
touches: [tools/build_game.py, tools/resources.py]
tags: [build, workflow]
verify_none: Build timing, which no harness scenario shows; the proof is build_times.py numbers.
---

# Stage B times a day after it stopped taking a pool slot

**Why**: [stage-b-no-pool-slot](/tasks/stage-b-no-pool-slot.md) removed Stage B's slot wait (it waited a median of 209 s of DS1's 253 s). Its "Done when" needs a day of worker builds, which only exist after the merge. Its own after-runs had busy slots and 19.5 GB commit free. The 16 GB `COMMIT_RESERVE_GB` then left room for 1 worker, so both games ran serial in about 70 s, above the 60 s DS1 target. With memory for 4 workers, DS1 took 38 s and DS2 30 s.

## Do
1. `tools/build_times.py --stage B` over builds since the merge, without the `DS_JOBS` runs: compare the median total, pool-wait and worker count with the parent's table.
2. If most Stage B runs are serial (`workers 1`) because of the commit cap, measure whether Stage B could safely use a smaller reserve. Its 4 workers peaked at 4.9-6.1 GB in all. If not, accept serial (about 70 s, still well under 253 s).
3. Put the before/after table in the Result.
