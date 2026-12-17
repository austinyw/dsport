---
type: task
title: 'Cap parallel Stage A build workers by free commit memory'
description: 'Several build_ds2.py/build_game.py Stage A runs at once (8 pool workers of 0.8-1.8 GB each) exhaust the 96.7 GB commit limit and crash harness gemrb.exe runs with 0xC0000409.'
status: draft
task_state: done
parent: ds2-windowed-c0000409-parallel-crash
priority: 3
size: S
depends_on: []
touches: [tools/build_game.py]
tags: [build, flaky, memory, workers]
verify_none: 'build tooling only: the pool size changes no build output; proven by a DS2 ab build that capped its Stage B pool (Result)'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T11:40:00Z
---

# Cap Stage A build workers by free commit

**Opened (agent, 2026-12-11):** from [ds2-windowed-c0000409-parallel-crash](/tasks/ds2-windowed-c0000409-parallel-crash.md).

## Context
- `build_game.py:50-53` sets `BUILD_WORKERS = min(8, cpu_count // 4)` per build (DS2 uses it too). On 2026-12-11 at 11:24, 4 Stage A builds ran at once: each had a parent of ~2.5 GB plus 8 workers of 0.8-1.8 GB, about 50 GB in total, which left 10.5 GB of the 96.7 GB commit limit free.
- System event 2004 (low virtual memory) fired 18 times on 12-11. Every time, ~2.8 GB `python.exe` build parents were the top consumers, and harness `gemrb.exe` runs (~630 MB each) died with 0xC0000409 within seconds of the events. The `MemoryError` in `dlgbuild.merge_alts` in pitfalls.md is likely the same cause.

## Approach
1. Before creating the pool, read free commit (`GlobalMemoryStatusEx`: `ullAvailPageFile`) and lower `BUILD_WORKERS` so that workers x ~1.8 GB plus a reserve (e.g. 16 GB for harness runs) fits. `DS_JOBS` still overrides.
2. Or, as an alternative: add a machine-wide counting semaphore (a named Windows semaphore, or lock files in main's `work/`) that allows at most 2 Stage A pools at a time.
3. Measure the peak per-worker size (the DS2 `merge_alts` step) and use it for the estimate.

## Justification
Every low-commit episode crashes random scenarios in other workers' gates (rerun minutes each, or a false gate failure) and can kill a build with `MemoryError`.

## Done when
With `workers.py -n 6` busy, no event 2004 is logged for a day, or a test run shows that 4 simultaneous builds keep free commit above the reserve.

## Result (agent, 2026-12-11)
- `build_game.pool_workers()` (`tools/build_game.py`) is read when each pool opens (Stage A dialog drains, Stage B DLG compile; DS2 goes through the same code): `min(BUILD_WORKERS, (free commit - 16 GB) // 2.0 GB)`, at least 1, with free commit from `GlobalMemoryStatusEx.ullAvailPageFile`. It prints `build pool: N workers, not 8 (...)` when it lowers the count. `DS_JOBS` still overrides; off Windows nothing changes.
- Measured (approach 3): a DS2 `build_ds2.py ab` with 8 workers, sampled every 2 s while 5 other DS2 builds ran: parent peak 3.55 GB, worker peak 2.14 GB, build total 15.1 GB. Other builds' workers were 0.8 GB at start and 1.2-2.1 GB in the drains, so `WORKER_PEAK_GB = 2.0`.
- Live check: in that build, Stage A opened 8 workers. Stage B then saw 12.4 GB free and opened 1 worker (`build pool: 1 workers, not 8 (12.4 GB commit free, ...)`; the line was printed before the estimate went from 1.8 to 2.0 GB). The build exited 0. Free commit on the machine was 8.4 GB at 16:16, with 6 uncapped builds from other worktrees (each about 15 GB).
- Not shown: the "Done when" day without event 2004. The other worktrees still ran the old code, so this needs the merge and a day of `workers.py -n 6`. Remaining gap: builds that open their pools at the same moment all see the same free commit. A machine-wide limit on pools (approach 2) would close it: [build-pool-machine-semaphore](/tasks/build-pool-machine-semaphore.md), proposed.
- Cost: when free commit is under ~18 GB, a pool runs with 1 worker. The gate's DS2 rebuild then took about 48 min for Stage A (16:32-17:20, one worker at 15.9 GB free) and about 6 min for Stage B (1 worker at 14.7 GB), against ~8 min for Stage A at 8 workers. The gate passed for ds1 and ds2 (`session.py gate --build`, finish precheck passed). If that wait is too long, a machine-wide pool limit that queues builds is the better trade (see the follow-up).

## Open questions for the user (agent, 2026-12-11, after verifier fail 1)
- The serial-build cost the verifier asked for is already in the Result ("Cost" bullet, commit 14eaca6b): 1 worker under ~18 GB free, about 48 min for DS2 Stage A against ~8 min at 8 workers.
- Why no 4-build test: at 19:40 today free commit was 25.2 GB of 80.5 GB, with 5 large `python.exe` builds already running and no event 2004 in the last 6 h. Four new build parents (about 3.5 GB each before any pool opens) use about 14 GB, more than the 9 GB above the 16 GB reserve. They also all read the same free value when their pools open (the known gap). `pool_workers()` can only shrink pools, so a run of 4 builds cannot show free commit staying above 16 GB. Only a machine-wide limit ([build-pool-machine-semaphore](/tasks/build-pool-machine-semaphore.md)) could do that.
- The day without event 2004 needs this branch merged first (other worktrees still build with the old code), and a verifier cannot merge before "Done when" holds. Please choose one:
  1. Merge as is (`session.py finish build-pool-commit-cap`), then check `Get-WinEvent -FilterHashtable @{LogName='System'; Id=2004}` after a day of `workers.py -n 6`.
  2. Reword "Done when" to "pools shrink when free commit is low" (shown: 12.4 GB free gave 1 worker) and promote build-pool-machine-semaphore for the reserve guarantee.
  3. Drop this task in favour of build-pool-machine-semaphore, if the 48 min single-worker builds cost too much.
- More evidence (finish gate after merging main, same day): this branch's DS2 rebuild opened its pools with 1 worker (15.5 GB, later 5.4 GB free), and still died with `MemoryError` in `dsrc.compile_dir`, in the parent process. When other builds have used the commit, shrinking the pool is not enough. Only a limit on concurrent builds (the semaphore follow-up) protects the reserve. A rerun at 23 GB free passed the gate for ds1 and ds2.

## Verifier

### Verifier fail 1 (2026-12-11)

Reasons: The task is marked `task_state: done`, but neither "Done when" condition has been shown. Event 2004 was still logged 19 times on 2026-12-11. The author's only measurement with many builds running found 8.4 GB of commit free, which is below the 16 GB reserve. The author's own Result says the day-long check is still owed. Either show a test run where 4 builds run at once with the new `pool_workers()` code and free commit stays above 16 GB the whole time (sampled log), or leave the task open (not `done`) until the merge and a day of `workers.py -n 6` with no event 2004. The Result should also mention the serial-build cost: with 13.3 GB free right now, every new pool would open with 1 worker, and the gate rebuild with 1 worker took about 48 minutes for Stage A.

- check-done-when: fail - `Get-WinEvent` shows event 2004 was logged 19 times today, the latest at 12:00, and free commit right now is 13.3 GB, below the 16 GB reserve; there is no day without the event and no run of 4 builds staying above the reserve, which the Result itself admits ("Not shown").
- check-scenarios: n/a - the branch changes no files under `tests/scenarios/`; the change is build tooling only. I called `pool_workers()` directly: 10/18/20/40 GB free gives 1/1/2/8 workers, with the "build pool: N workers" line printed when it lowers the count.
- check-loosened: n/a - `git diff main...HEAD -- tests/` is empty.
- check-todo-delta: n/a - this is a build-tooling change to `tools/build_game.py`, not a translator task.
- check-followups: pass - `build-pool-machine-semaphore.md` is a proposed, separate task for pools that open at the same moment, and this task's "Done when" does not depend on it.

## Result (user decision, 2026-12-12): done
Marked done by the user. Evidence (agent, 2026-12-12): `pool_workers()` is on main (`tools/build_game.py`), and the machine-wide pool limit [build-pool-machine-semaphore](/tasks/build-pool-machine-semaphore.md) merged at 2026-12-11 22:22 (done). `Get-WinEvent System Id 2004` over two days: 20 events on 12-11, the last at 20:xx; none since the semaphore merge (about 17 h to the check, with workers running).
