---
type: task
title: 'Stage B: stop queueing for a build-pool slot'
description: 'Stage B does 13-28 s of real work but spends 60-83% of its time waiting for one of the 2 machine-wide pool slots. Run it without a slot (serial, or a small pool outside buildslots) when that is faster end to end.'
status: draft
task_state: open
priority: 3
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
