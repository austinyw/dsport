---
type: task
title: 'Shrink the Stage A pool worker start state'
description: 'Cut what each spawned Stage A worker loads (per build-worker-memory-profile) so more workers fit in the commit limit: two full pools without hitting the cap, or room for a third slot.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/build-worker-memory-profile.md]
touches: [tools/translate/driver.py, tools/resources.py, tools/buildslots.py]
tags: [build, memory]
verify_none: Build tooling; proof is identical Stage A output (byte compare of WORK/<game>/src against a build before the change) plus the commit numbers.
---

# Shrink the Stage A pool worker start state

**Opened (user, 2026-12-18)**, from the build-speed review. Do what [build-worker-memory-profile](/tasks/build-worker-memory-profile.md) found worth doing; if it rejected this, close as rejected.

## Candidates (pick by the profile's numbers)
- Load only what a dialog drain reads instead of the whole GPL and records in `driver._init_worker`.
- Share read-only data once (e.g. a memory-mapped GPL / pickled tables in `multiprocessing.shared_memory`) instead of a copy per worker.
- Drop caches a worker builds but never reuses.

## Done when
- Stage A output for DS1 and DS2 is byte-identical to the build before the change (diff `WORK/<game>/src` of two builds from the same commit's inputs).
- Peak commit per worker is measured again and `resources.WORKER_PEAK_GB` updated; the Result says how many workers two DS2 pools now get with the 16 GB reserve, and whether `DS_POOL_SLOTS=3` now fits (if so, raise the default and say so).
- DS1 and DS2 gate builds pass.
