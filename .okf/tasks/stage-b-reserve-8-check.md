---
type: task
title: 'Stage B with its 8 GB reserve: times and memory a day later'
description: 'A day after stage-b-times-after-a-day merged STAGE_B_RESERVE_GB = 8: check Stage B worker counts and medians in build_times.py, and that no low-memory event (2004) or 0xC0000409 harness crash came with it; raise the reserve back if one did.'
status: draft
task_state: proposed
parent: stage-b-times-after-a-day
priority: 3
wait_runs: 30
size: S
depends_on: [/tasks/stage-b-times-after-a-day.md]
touches: [tools/resources.py]
tags: [build, workflow]
verify_none: Build timing and machine memory, which no harness scenario shows; the proof is build_times.py numbers and the System event log.
---

# Stage B with its 8 GB reserve: times and memory a day later

**Why**: [stage-b-times-after-a-day](/tasks/stage-b-times-after-a-day.md) found 68% (DS1) and 71% (DS2) of Stage B builds serial: two 8-worker Stage A pools left 10.7-12.2 GB after their reservations, under the 16 GB `COMMIT_RESERVE_GB`. It gave Stage B its own `STAGE_B_RESERVE_GB = 8`, which would have given 2-3 workers in every sample of that load. Serial took a median of 85 s (DS1) / 96 s (DS2); 2-4 workers took 52-58 s / 42-60 s. The lower reserve has not been seen under a day of real load yet.

## Do
1. Use the parent's split of `work/build-times.jsonl` (Stage B records since the merge, without `DS_JOBS` runs over 4 workers or pids that logged a Stage B slot in `work/build-pool.log`): median total and worker counts per game, beside the parent's table.
2. `Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Resource-Exhaustion-Detector'; StartTime=<merge>}`: any 2004 event, and any harness `exit code 3221226505` in `work/worker-logs` since the merge. If one fell while a Stage B pool was open, set `STAGE_B_RESERVE_GB` back up (12, or 16).
3. Put the table and the event count in the Result.
