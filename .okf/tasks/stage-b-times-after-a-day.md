---
type: task
title: 'Stage B times a day after it stopped taking a pool slot'
description: 'Check build_times.py a day after stage-b-no-pool-slot merged: Stage B pool-wait near 0, median under 60 s (DS1) / 40 s (DS2). If commit memory often forces it serial, decide whether Stage B may book less than the 16 GB reserve.'
status: draft
task_state: done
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

## Result
2026-12-19. Players notice nothing: this is build wall time for workers and the user's builds, no game change.

**Data**: `work/build-times.jsonl`, Stage B records from the merge (2026-12-18 09:48) to 23:26, without the parent's own tree and without runs over 4 workers (`DS_JOBS`; Stage B's cap is 4). 10 DS1 and 7 DS2 runs came from branches forked before the merge (their pids still logged a Stage B slot `wait` in `work/build-pool.log`) and waited a median of 1431 s / 1213 s for a slot, then ran serial. That ends as those branches merge main, so they are left out too.

| Stage B | before: parent's table, median total (pool-wait) | after, new code: median total (pool-wait max) | after: workers 1 / 2 / 3 / 4 (runs) | after: median by workers 1 / 2 / 3 / 4 |
|---|---|---|---|---|
| DS1 | 252.9 s (208.8 s) | 78.2 s (0.06 s), 65 runs | 44 / 12 / 4 / 5 | 84.6 / 57.8 / 54.6 / 51.5 s |
| DS2 | 91.3 s (55.0 s) | 92.0 s (0.08 s), 49 runs | 35 / 9 / 3 / 2 | 96.4 / 59.8 / 43.9 / 42.0 s |

The pool wait is gone (max 0.08 s), and DS1's median fell from 253 s to 78 s. Both miss the 60 s / 40 s targets because 68% (DS1) and 71% (DS2) of the runs were serial. DS2's median stayed level: its old wait was shorter, and serial DS2 takes 96 s.

**Why serial**: the commit cap. `tools/resources.py` under the usual load (8 sessions, two 8-worker Stage A pools) showed 29.6 GB free commit, 12.2 GB after the pools' reserved growth. A 5-minute sample (30 readings, 10 s apart) gave free commit min 25.7 / median 28.2 GB, and after reservations min 10.7 / median 12.2 GB. Stage B workers that size would give, per reserve: 16 GB 1 worker in 30/30; 12 GB 1 in 30/30; 10 GB 1 in 28, 2 in 2; 8 GB 2 in 7, 3 in 23.

**Change**: Stage B now leaves `resources.STAGE_B_RESERVE_GB = 8` instead of 16 (`build_game.pool_workers(free, reserve_gb)`; Stage A keeps 16). Why it is safe: the sizing still books n × 1.3 GB for its workers against what other pools may still grow. So even if every open pool reached its peak at once, 8 GB of commit stays free, twice `GEMRB_FLOOR_GB` (a harness GemRB waits under 4 GB). The real free commit stayed 13-15 GB above that worst case in the sample. Stage B's 4 workers peaked at 4.9-6.1 GB in all (parent). No low-memory event (System log, Resource-Exhaustion-Detector 2004) has fallen since 2026-12-14, before the cap existed. Expected gain: 2-3 workers in place of serial, about 30 s (DS1) and 35-50 s (DS2) per build. This branch's own `build_game.py ab` (2026-12-19, busy machine: Stage A found no slot in 30 min and ran serial) logged `ds1 Stage B 51.7 s (4 workers) ... pool-wait 0.0`. Right after it, `resources.py` read 16.2 GB after reservations, which gives 1 worker at a 16 GB reserve and 4 at 8 GB. `resources.py --selftest` and `build_times.py --selftest` pass. [stage-b-reserve-8-check](/tasks/stage-b-reserve-8-check.md) (proposed) checks a day of it: times, and no 2004 event or 0xC0000409 crash.
