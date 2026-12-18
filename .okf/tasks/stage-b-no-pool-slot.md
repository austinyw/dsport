---
type: task
title: 'Stage B: stop queueing for a build-pool slot'
description: 'Stage B does 13-28 s of real work but spends 60-83% of its time waiting for one of the 2 machine-wide pool slots. Run it without a slot (serial, or a small pool outside buildslots) when that is faster end to end.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/build_game.py, tools/buildslots.py, tools/resources.py]
tags: [build, workflow]
verify_none: Build concurrency, which no harness scenario shows; the proof is build_times.py and pool_waits.py numbers before and after, plus a normal gate build of each game.
---

# Stage B: stop queueing for a build-pool slot

**Opened (user, 2026-12-18)**, from the build-speed review: builds queue for the 2 pool slots (`DS_POOL_SLOTS`), and Stage B is the worst case.

## Numbers (tools/build_times.py, 2026-12-17 21:00 to 2026-12-18 01:10, 10 builds each)
| Stage | median total | pool-wait | dialogs | scripts |
|---|---|---|---|---|
| DS1 Stage B | 252.9 s | 208.8 s (83%) | 28.2 s | 4.3 s |
| DS2 Stage B | 91.3 s | 55.0 s (60%) | 13.1 s | 5.2 s |

Max pool-wait was 1,800 s (the 30-min `WAIT_MIN`, then serial anyway). `tools/pool_waits.py` (last 24 h): 284 of 359 pools waited, 2,702 min in all.

## Code
`build_game.compile_game` (used by both games; `build_ds2.py` calls it) opens `build_pool(f'{lay.name} Stage B', lambda n: ProcessPoolExecutor(max_workers=n))` around `dsrc.compile_dir` (dialogs) and the BAF->BCS step (`tools/build_game.py` ~line 690). `build_pool` takes a `buildslots` slot and a `resources.reserve_pool` memory reservation.

## Approach (suggested)
1. Time Stage B serial (`DS_JOBS=1`) and at 2-4 workers on both games, uncontended. If serial is within ~30 s of the pool, run it serial and take no slot or reservation.
2. Otherwise give Stage B a small fixed pool (2-4 workers) that takes no `buildslots` slot but still books its memory with `resources` (so commit stays safe).
3. Keep `DS_JOBS` behaviour; update the `build_pool` docstring, `buildslots.py`'s docstring and `resources.py`'s limit list.

## Done when
Gate builds of DS1 and DS2 pass; `build_times.py` over the next day of workers shows Stage B pool-wait near 0 and Stage B median total under 60 s (DS1) / 40 s (DS2), with the before/after table in the Result.

## Result (2026-12-18)
**Result:** Stage B now runs a pool of at most 4 workers (`build_game.STAGE_B_WORKERS`) that takes no `buildslots` slot. It still books its memory with `resources.reserve_pool`, but with `wait_min=0`: if commit is short it runs serial at once and never waits for other pools. `build_pool(what, make, slot=True, max_workers=None)`; Stage A is unchanged; `DS_JOBS` still skips the slot and the reservation. Docstrings updated in `build_game.build_pool`, `buildslots.py`, `resources.py`, and in working-rules.md (build timing). Players notice nothing: this is build tooling only. The game output is unchanged (same dialog, script, area and string counts in every run below).

Step 1, whole Stage B with `DS_JOBS` (no slot), measured 2026-12-18 while other workers were running (so "uncontended" only means no slot wait):

| workers | DS1 Stage B | DS2 Stage B |
|---|---|---|
| 1 (serial) | 66.7 s / 88.9 s | 100.2 s |
| 2 | 47.2 s | 42.7 s |
| 4 | 38.4 s | 30.1 s |
| 8 (old `BUILD_WORKERS`) | 34.1 s | 25.1 s |

Serial is 30-70 s slower than a pool, so step 2: a fixed pool of 4 workers, which gets within 4-5 s of 8 workers. Peak commit at 4 workers (`build/peak.py`, every child process polled every 0.2 s): DS1 6.1 GB in all, largest process 2.45 GB; DS2 4.9 GB, largest 1.74 GB. This matches `resources.WORKER_PEAK_GB` = 2.0, so the reservation sizes stay as they are.

After: default builds (no `DS_JOBS`) on this branch, with both slots held by two DS2 Stage A pools and 19.5 GB commit free. The commit cap left 1 worker, so both ran serial at once with no wait: DS1 `build_game.py b` exit 0, Stage B 69.7 s, pool-wait 0.0; DS2 `build_ds2.py b` exit 0, Stage B 69.4 s, pool-wait 0.0. `resources.py --selftest` passed.

| Stage | before: median total (pool-wait) | after: this branch, slots busy |
|---|---|---|
| DS1 Stage B | 252.9 s (208.8 s) | 69.7 s (0.0 s), serial; 38.4 s with memory for 4 |
| DS2 Stage B | 91.3 s (55.0 s) | 69.4 s (0.0 s), serial; 30.1 s with memory for 4 |

Not met yet: the "next day of workers" medians cannot exist before this merges. Under load, Stage B runs serial whenever commit is short (about 70 s), which is above the 60 s DS1 target. Follow-up [stage-b-times-after-a-day](/tasks/stage-b-times-after-a-day.md) checks `build_times.py` a day after the merge.
