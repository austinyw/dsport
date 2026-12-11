---
type: task
title: 'ds2_shake still misses the ScreenShake log line about 1 gate run in 3'
description: 'The wait 1500 added by ds2-shake-log-race did not end the race: the lib runner reported PASS while the harness log check failed.'
status: draft
task_state: done
parent: follow-order-flaky-under-load
priority: 3
size: S
depends_on: []
touches: [tests/scenarios, tools/lib_ticks.py]
tags: [ds2, harness]
verify: [ds2_shake]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T02:40:00Z
---

# ds2_shake log race, residual

**Opened (agent, 2026-12-11):** from [follow-order-flaky-under-load](/tasks/follow-order-flaky-under-load.md).

## Context
- `session.py gate follow-order-flaky-under-load --build`, 3 runs of DS2 (-j4, 3 lib): runs 1 and 3 had 13/13; run 2 had 12/13 with `ds2_shake` FAIL `expect FAIL SHAKE: D2RG3801 ran ScreenShake` (lib runner, 0.7 s, ticks 53). `build/lib_ticks/runner-ds2.log` showed `RUN end ds2_shake PASS ... ticks=53` and no `screenshake` line.
- The scenario already has `{"wait": 1500}` after the `until` (fix from [ds2-shake-log-race](/tasks/ds2-shake-log-race.md); pitfalls.md "A lib-runner `log` step misses an action ..."). In 53 ticks, a 1500 ms wait may not be enough game time, or the Logger thread had not flushed.

## Approach
1. Check how the lib runner turns `wait` ms into ticks, and whether ScreenShake ran at all (debugmode 8 lines after RUN end).
2. Make the log check wait for the line itself (an `until`-style log poll in `lib_ticks.run_batch`, or a Logger drain before `RUN end`) instead of a fixed wait.

## Justification
A flaky gate scenario refuses unrelated finishes.

## Done when
`ds2_shake` passes 10 consecutive `harness.py --gate`/`--all --ds2` runs at -j4.

## Result (agent, 2026-12-11)
- **Cause**: the `wait` was long enough; the race was the Logger. GemRB's `Logger::LogMsg` only queues, and a separate thread hands the queue to the writers (`core/Logging/Logger.cpp`, `ProcessMessages`; `Logger::Flush` does not drain the queue). The runner printed `RUN end` from the main thread with the `ScreenShake` line possibly still queued. Because `ds2_shake` is the only DS2 `debugmode` 8 scenario, it runs alone in its own process, which ends with `TerminateProcess`. So a line still queued at `RUN end` was lost outright. That matches the gate log in Context: `RUN end ... PASS` and no `screenshake` line anywhere.
- **Fix**: `tools/lib_ticks/logic_runner.cpp` `DrainLogs()`, called in `Runner::End` before `RUN end`. It logs a `LibDrain` marker (level `INTERNAL`, never filtered by `LogMsg`) and waits (10 s cap, `RUN drain timeout` on expiry) until the runner's own `DrainLogWriter` sees it. The logging thread hands each message to every writer in queue order, so every earlier line is written by then. It then calls `FlushLogs` and `fflush(stdout)`. Side effect: one `[LibDrain]: <n>` line per scenario in the runner log.
- **Evidence**: `build/lib_ticks/runner-ds2.log` after one run has the lines in order `Action: 254 screenshake(...)`, `[LibDrain]: 1`, `RUN end ds2_shake PASS ... ticks=53`. Ten consecutive `harness.py --all --ds2 -j4` runs: `ds2_shake` passed all 10, and every run ended 54/54. Run 5 needed reruns for two windowed scenarios, `ds2_ending_movie` and `ds2_dscombat_steal_breath`. Both crashed with exit 0xC0000409 one second apart, 4-6 s in, with no FATAL or assert line, and both passed on rerun. That is unrelated to the lib runner and filed as [ds2-windowed-c0000409-parallel-crash](/tasks/ds2-windowed-c0000409-parallel-crash.md).
- Docs: pitfalls.md entry updated; `.okf/testing/gemrb-library-mode.md` "Steps" notes the drain.
