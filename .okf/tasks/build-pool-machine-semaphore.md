---
type: task
title: 'Limit Stage A/B build pools machine-wide with a named semaphore'
description: 'The free-commit cap in build_game.pool_workers reads free memory once per pool; builds that open pools together all see the same free commit and still overcommit.'
status: draft
task_state: proposed
parent: build-pool-commit-cap
priority: 3
size: S
depends_on: []
touches: [tools/build_game.py]
tags: [build, flaky, memory, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T16:30:00Z
---

# Machine-wide limit on build pools

**Opened (agent, 2026-12-11):** from [build-pool-commit-cap](/tasks/build-pool-commit-cap.md).

## Context
- `build_game.pool_workers()` lowers each pool's worker count from the free commit seen when the pool opens (16 GB reserve, 2.0 GB per worker). Pool workers start at ~0.8 GB and grow to 2.1 GB over minutes, and the parent grows to 3.55 GB. Two or more builds that open their pools within that window each count the same free commit and can still run the machine out (on 2026-12-11, 6 DS2 builds of ~15 GB each left 8.4 GB free).

- With only the per-pool cap, a short-memory DS2 build runs serially: Stage A took ~48 min at 1 worker against ~8 min at 8 (2026-12-11). Queueing pools to run at full width is likely faster overall than many serial builds.

## Approach
1. Hold a named Windows semaphore (`CreateSemaphoreW`, e.g. `Local\dsport-build-pool`, count 2) for the life of each pool in `build_game.py` (both stages). A build that waits prints a line and keeps the serial fallback (e.g. run with 1 worker after a timeout instead of blocking forever).
2. Keep `pool_workers()` as the per-pool cap; `DS_JOBS` skips both.

## Justification
Commit exhaustion crashes other workers' harness runs with 0xC0000409 and builds with `MemoryError` (pitfalls.md); the per-pool cap alone does not cover pools that open together.

## Done when
Six builds started together never have more than 2 pools open at once (log lines), and free commit stays above the reserve during the run.
