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
Gate builds of DS1 and DS2 pass; default (no `DS_JOBS`) builds of each game show Stage B pool-wait 0 and Stage B under 60 s (DS1) / 40 s (DS2), with the before/after table in the Result. (Reworded per user, 2026-12-18: the day-long median is [stage-b-times-after-a-day](/tasks/stage-b-times-after-a-day.md).)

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

## Verifier

### Verifier fail 1 (2026-12-18)

Reasons: The code change works. In my default runs Stage B took no slot and waited 0 s: DS1 took 54.8 s with 4 workers and DS2 took 35.9 s with 3 workers, both under the targets, and both gates passed. But the task's Done-when asks for `build_times.py` medians over the next day of worker builds. That cannot be measured before the merge, and the Result says 'Not met yet'. The missing part was moved into the follow-up task stage-b-times-after-a-day, which is this task's own Done-when, not new scope. The author must do one of two things. (a) With the user's agreement, reword the Done-when to something that can be checked before the merge: default (no DS_JOBS) builds of each game show pool-wait 0 and Stage B under 60 s (DS1) and 40 s (DS2). Then record runs that meet it in the Result; my numbers above qualify. The day-long median then stays in the follow-up as a real post-merge check. (b) Or keep this task open until a day of worker builds exists, and drop the follow-up.

- check-done-when: fail - My default (no DS_JOBS) runs passed: `build_game.py b` exit 0 with 'ds1 Stage B 54.8 s (4 workers) … pool-wait 0.0' and `build_ds2.py b` exit 0 with 'ds2 Stage B 35.9 s (3 workers) … pool-wait 0.0'; the gates passed 15/15 (DS1) and 12/12 (DS2). But the Done-when needs `build_times.py` medians over the next day of workers, and `build_times.py --stage B --tree stage-b-no-pool-slot` only shows this branch's 8 and 7 test builds (mixed DS_JOBS 1/2/4/8; the newest gate builds took 75.7 s and 87.5 s, both over target), and the Result itself says 'Not met yet'.
- check-scenarios: n/a - `git diff main...HEAD --stat` touches only tools/build_game.py, buildslots.py, resources.py and .okf docs, with no file under tests/scenarios/.
- check-behavior: n/a - The diff only changes how build_pool gets a slot and books memory for Stage B (slot=False, max_workers=4, wait_min=0), so players notice nothing; my DS1/DS2 gate runs on the rebuilt games passed 15/15 and 12/12.
- check-loosened: n/a - `git diff main...HEAD --stat` shows no change under tests/, and receipt.py --loosened found nothing.
- check-todo-delta: n/a - This is build tooling (build_pool slot and memory booking), not a ds1_/ds2_ translator or script patch.
- check-followups: fail - The new .okf/tasks/stage-b-times-after-a-day.md step 1 ('build_times.py --stage B over builds since the merge… compare the median total, pool-wait…') is this task's own Done-when line (day of workers, pool-wait near 0, medians under 60/40 s), moved out instead of met.

## Open question for the user (2026-12-18)
Verifier fail 1 needs a choice only you can make. The code is done and passed both gates (DS1 15/15, DS2 12/12); in the verifier's default runs (no `DS_JOBS`) Stage B took no slot, waited 0.0 s, and ran DS1 54.8 s (4 workers) / DS2 35.9 s (3 workers), under the 60 s / 40 s targets. What fails is the Done-when line "build_times.py over the next day of workers", which cannot be measured before the merge.
- **(a) recommended:** reword Done-when to "default (no DS_JOBS) builds of each game show pool-wait 0 and Stage B under 60 s (DS1) / 40 s (DS2)", record the verifier's runs above in the Result, set `task_state: done`; the day-long median stays in follow-up [stage-b-times-after-a-day](/tasks/stage-b-times-after-a-day.md) as a post-merge check (it could use `wait_runs`/`wait_since` so no worker claims it early).
- **(b)** keep this task unmerged until a day of worker builds exists and drop the follow-up. That cannot work as written: worker builds only use the new Stage B after the merge, so the day of data never comes while it waits.
Reply (a) or (b); with (a), the next session only edits this file and the Result.

## User answer (2026-12-18)
**(a)** (user). Done when reworded as above. Evidence for it (verifier fail 1's default runs, no `DS_JOBS`): Stage B took no slot, pool-wait 0.0 s, DS1 54.8 s (4 workers), DS2 35.9 s (3 workers); both gates passed (DS1 15/15, DS2 12/12). The code was already merged (3ab7295b). Follow-up stage-b-times-after-a-day promoted for the post-merge day of worker builds.
