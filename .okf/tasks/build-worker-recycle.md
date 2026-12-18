---
type: task
title: 'Recycle Stage A pool workers before they grow to peak'
description: 'If build-worker-memory-profile shows workers grow from ~0.8 to ~2 GB by accumulating per-job state, restart each after N jobs (or clear the state) so the peak per worker drops.'
status: draft
task_state: rejected
priority: 2
size: S
depends_on: [/tasks/build-worker-memory-profile.md]
touches: [tools/translate/driver.py, tools/resources.py]
tags: [build, memory]
verify_none: Build tooling; proof is identical Stage A output plus the commit numbers.
---

# Recycle Stage A pool workers before they grow to peak

**Opened (user, 2026-12-18)**, from the build-speed review. Do it only if [build-worker-memory-profile](/tasks/build-worker-memory-profile.md) shows the growth is per-job state; if it rejected this, close as rejected.

## Approach (suggested)
- Python 3.11+ `ProcessPoolExecutor(max_tasks_per_child=N)` in `driver.open_pool`, or clear the accumulating state at the start of each job. Recycling costs a fresh `_init_worker` each time: pick N so the start cost stays small against the saving.
- Check that no job relies on state an earlier job left in the worker (that would also be a correctness bug in the parallel build).

## Done when
Stage A output for DS1 and DS2 is byte-identical to the build before the change; peak commit per worker and Stage A time are measured before and after (same worker count) and `resources.WORKER_PEAK_GB` is updated; DS1 and DS2 gate builds pass.

## Result
**Rejected (2026-12-18) from [build-worker-memory-profile](/tasks/build-worker-memory-profile.md).** The growth is not per-job state that piles up: a worker's peak is set inside a single heavy job (DS2 `G0460001` +678 MB commit in one 749 s job, DS1 `G2110001` +715 MB), which a restart between jobs cannot lower. What does accumulate across jobs is `core._FORMULA_CACHE` / `_TEXT_CACHE` (~150 MB after 40 DS1 jobs), already capped at 200,000 entries and kept on purpose for speed; recycling would drop it at the cost of a 17 s (DS1) / 29 s (DS2) `_init_worker` per restart. Numbers: [plaintext-sources-pipeline](/pipeline/plaintext-sources-pipeline.md), "Pool worker memory".
