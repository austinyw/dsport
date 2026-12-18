---
type: task
title: 'Profile a Stage A pool worker: what fills its ~2 GB'
description: 'Each Stage A pool worker grows from ~0.8 GB to ~2.1 GB commit, which caps two DS2 pools at the machine limit. Measure what the start size and the growth are made of, to decide between shrinking the start state and recycling workers.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.okf/pipeline/plaintext-sources-pipeline.md, .okf/tasks/build-worker-memory-shrink.md, .okf/tasks/build-worker-recycle.md]
tags: [build, memory]
verify_none: Measurement only; numbers in the Result.
---

# Profile a Stage A pool worker: what fills its ~2 GB

**Opened (user, 2026-12-18)**, from the build-speed review. Memory, not the slot count, is what limits builds: 67 slots in the last 24 h were handed back because the commit cap left one worker (`tools/pool_waits.py`). Machine: 32 threads, 64 GB RAM, 96.7 GB commit limit.

## Known
- `resources.WORKER_PEAK_GB = 2.0` (DS2 dialog drains, measured 2026-12-11); workers start ~0.8 GB and grow over minutes; the parent reaches ~3.55 GB (`build-pool-machine-semaphore`).
- Windows spawns, so each worker rebuilds its state in `driver._init_worker` (`tools/translate/driver.py`): it re-reads the GPL (`gff.GFF(gpl_path)`), item types, builds its own `Ctx` with `areas_lite`, `records`, doors, toggle sets. Whether that is the 0.8 GB is a guess.

## Do
1. One DS2 Stage A with `tracemalloc` (or `psutil` RSS/commit samples per worker plus a `tracemalloc` snapshot at init end and at peak), workers at their normal count. Break the start size down by object (GFF, records, Ctx caches) and the growth by what accumulates (per-dialog caches, `_reg_*` dicts, recording proxies, leaked snapshots).
2. Same for DS1, briefly.
3. Write the breakdown into the concept and say which follow-up pays: [build-worker-memory-shrink](/tasks/build-worker-memory-shrink.md) (start state), [build-worker-recycle](/tasks/build-worker-recycle.md) (growth), both, or neither. Set the one that does not pay to `rejected` with the numbers.

## Done when
The breakdown (start MB by object, growth MB by cause, for one DS2 and one DS1 worker) is in the concept and both follow-ups are open or rejected from it.

## Result
**Done (2026-12-18).** Breakdown in [plaintext-sources-pipeline](/pipeline/plaintext-sources-pipeline.md) ("Pool worker memory"). The ~0.76 GB start is OpenBLAS's per-thread buffers (`import numpy` alone: 755 MB commit with 32 threads, 16 MB with `OPENBLAS_NUM_THREADS=1`); the translator state itself is 34-35 MB per worker (DS1 and DS2). Growth to 0.7-1.35 GB comes from the heap high-water of single heavy jobs (DS2 `G0460001` +678 MB, DS1 `G2110001` +715 MB; not returned afterwards) plus the bounded `core._FORMULA_CACHE` / `_TEXT_CACHE` (~150 MB after 40 DS1 jobs, capped at 200k entries). [build-worker-memory-shrink](/tasks/build-worker-memory-shrink.md) stays open, retargeted at `OPENBLAS_NUM_THREADS=1` (~0.74 GB per worker and parent); [build-worker-recycle](/tasks/build-worker-recycle.md) rejected (the peak is set inside one job). Runs: `DS_JOBS=2` (the machine had 16-20 GB free commit, so the normal pool would have got 1-3 workers), `OPENBLAS_NUM_THREADS=1` for the growth runs; DS2 stopped after ~147 of ~173 jobs at the 90 min limit (tracemalloc slows the drain about 5x), DS1 after ~125 jobs. Players notice nothing: build tooling, no game output changed (only docs and task files).
