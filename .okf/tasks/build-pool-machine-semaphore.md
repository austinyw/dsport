---
type: task
title: 'Limit Stage A/B build pools machine-wide with a named semaphore'
description: 'The free-commit cap in build_game.pool_workers reads free memory once per pool; builds that open pools together all see the same free commit and still overcommit.'
status: draft
task_state: done
verify_none: build-pool slots are process concurrency, which no harness scenario can show; the gate's real DS1/DS2 builds log each pool taking and releasing a slot, and a scratch 6-process test (task Result) showed the 2-pool peak, the killed-holder handover and the serial fallback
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

## Result (2026-12-11, interactive)
- `build_game.build_pool(what, make)` wraps both pools (Stage A `driver.open_pool`, Stage B `ProcessPoolExecutor`). It takes one of `POOL_SLOTS` = 2 (`DS_POOL_SLOTS`) named **mutexes** `Local\dsport-build-pool-<i>` with `WaitForMultipleObjects` (1 s waits, so Ctrl+C works), then reads `pool_workers()`. Mutexes instead of one counted semaphore: a build killed mid-pool would leak a semaphore count for as long as any other build held the handle, while its mutex goes to the next waiter as `WAIT_ABANDONED`. A pool that ends up serial (1 worker after the commit cap) releases the slot at once; no slot after `POOL_WAIT_MIN` = 30 min runs serial. `DS_JOBS`, `BUILD_WORKERS == 1` and non-Windows skip the slots.
- Log lines: `build pool (<game> Stage A): slot i of 2 taken [after N min] [(left by a killed build)]`, `... all 2 slots in use machine-wide, waiting up to 30 min`, `... released`, `... no slot after 30 min, running serial`.
- Checked with a scratch test running `build_pool` in 6 processes started together (fake pool, 3 s each, commit cap stubbed to 4 workers): peak 2 open pools, 3 waves, 9.0 s total. A holder killed at 2 s handed its slot to a third build in 0.2 s (`left by a killed build`). With the wait cut to 3 s, a third build ran serial (`pool=None`).
- Gate (c64ecfef): DS1 and DS2 built with every pool logging `slot 0 of 2 taken` / `released` (DS2 Stage B: 1 worker at 18.1 GB free, slot handed back at once); 12/12 DS2 gate scenarios and DS1 passed.
- Not done: six real DS2 builds together (about 90 GB of commit at full width). The next `workers.py -n 6` day shows it in the build logs (`build pool (... Stage A): ...` lines); the 16 GB reserve check is [build-pool-commit-cap](/tasks/build-pool-commit-cap.md)'s needs-user run.
