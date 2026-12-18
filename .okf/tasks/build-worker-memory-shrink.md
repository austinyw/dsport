---
type: task
title: 'Shrink the Stage A pool worker start state'
description: 'Cut the ~0.74 GB OpenBLAS thread buffers every build process commits on import of numpy (OPENBLAS_NUM_THREADS=1, per build-worker-memory-profile) so more workers fit in the commit limit: two full pools without hitting the cap, or room for a third slot.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/build-worker-memory-profile.md]
touches: [tools/paths.py, tools/resources.py]
tags: [build, memory]
verify_none: Build tooling; proof is identical Stage A output (byte compare of WORK/<game>/src against a build before the change) plus the commit numbers.
---

# Shrink the Stage A pool worker start state

**Opened (user, 2026-12-18)**, from the build-speed review. Do what [build-worker-memory-profile](/tasks/build-worker-memory-profile.md) found worth doing; if it rejected this, close as rejected.

## What the profile found (2026-12-18)
The start state is OpenBLAS, not translator data: `import numpy` (via `items.py`, which `driver.py` imports) commits ~755 MB in every process on this 32-thread machine (a ~23.6 MB buffer per thread); with `OPENBLAS_NUM_THREADS=1` it is 16 MB, and a worker after `_init_worker` holds 34-35 MB. The GPL, records and `Ctx` copies are ~3 MB together, so the old candidates (loading less GPL, shared memory) save nothing. Numbers: [plaintext-sources-pipeline](/pipeline/plaintext-sources-pipeline.md), "Pool worker memory".

## Do
- Set `OPENBLAS_NUM_THREADS=1` (`os.environ.setdefault`) before numpy is first imported, in a module every build entry point loads first (e.g. `paths.py`), so the build parent, Stage A and Stage B pool workers (spawned children inherit the environment) and other tools get it. Check no tool needs multi-threaded BLAS (numpy here is image and array work; `sprite3d_paint.py` has the only `@`, a 3-vector).
- Lower `resources.WORKER_PEAK_GB` by what the remeasure shows (expected ~2.0 -> ~1.3 GB) and the parent's share if `resources` counts it.

## Done when
- Stage A output for DS1 and DS2 is byte-identical to the build before the change (diff `WORK/<game>/src` of two builds from the same commit's inputs).
- Peak commit per worker is measured again and `resources.WORKER_PEAK_GB` updated; the Result says how many workers two DS2 pools now get with the 16 GB reserve, and whether `DS_POOL_SLOTS=3` now fits (if so, raise the default and say so).
- DS1 and DS2 gate builds pass.
