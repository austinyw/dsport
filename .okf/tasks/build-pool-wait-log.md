---
type: task
title: 'Log build-pool slot waits machine-wide and report them (tools/pool_waits.py)'
description: 'Each build pool appends its slot events (wait, take, release, serial) with a timestamp to main''s work/build-pool.log; tools/pool_waits.py sums how often and how long builds waited, so a day of workers.py -n 6 shows whether waits matter.'
status: draft
task_state: done
verify_none: slot logging is build-process bookkeeping, which no harness scenario can show; the gate's real DS1/DS2 builds wrote their events to main's work/build-pool.log and a scratch 6-pool test checked the log and the report (Result)
parent: build-pool-machine-semaphore
priority: 3
size: S
depends_on: []
touches: [tools/buildslots.py, tools/build_game.py, tools/pool_waits.py]
tags: [build, memory, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T23:00:00Z
---

# Log and report build-pool slot waits

**Opened (user, 2026-12-11):** after [build-pool-machine-semaphore](/tasks/build-pool-machine-semaphore.md), the user asked to measure the waits before building a build queue (item 1 of 4), and to have `session.py start` steer workers away from builds while the slots are full ([start-prefer-no-build-when-slots-busy](/tasks/start-prefer-no-build-when-slots-busy.md), item 3).

## Context
- The `build pool (...)` lines go to each build's own log, which is deleted with its worktree at finish, and they carry no time.
- Worker sessions use the 1-hour prompt cache (worker logs show `ephemeral_1h_input_tokens` only), so a wait matters when a worker goes past an hour without a model call: the next call re-writes its whole context.

## Approach
1. Move the slot code out of `build_game.py` into `tools/buildslots.py` (also importable by `session.py` without the build's imports).
2. Every slot event appends a tab-separated line to `paths.MAIN/work/build-pool.log`: ISO time, pid, pool name, event (`wait`, `take`, `release`, `serial`, `cap`), slot, minutes waited.
3. `tools/pool_waits.py [--hours N]`: pools opened, how many waited, total and longest wait, serial fallbacks, and pools whose wait plus hold passed 60 min.

## Done when
A real build writes its events to main's `work/build-pool.log`, and `pool_waits.py` summarises them (checked on a scratch run of 6 contending pools).

## Result (2026-12-11, interactive)
- `tools/buildslots.py` holds the slot code (`take`, `give`, `busy`, `log`); `build_game.build_pool` calls it. Each event is one line in main's `work/build-pool.log`, written through a `FILE_APPEND_DATA`-only handle: with Python's `'a'` mode a scratch test of 6 pools lost 3 of 14 lines to concurrent writes; with the append handle two runs kept all 19 of 19.
- `tools/pool_waits.py [--hours N]`: on the scratch log, 7 pools, 5 waited (1.0 min in all, longest 0.3 min), 1 commit-cap hand-back. `busy()` read 2 while two test pools were open, 1 before and after (main's rebuild held the other slot).
- Gate (both games built, DS1 14/14, DS2 15/15): the gate's own builds wrote 8 events to main's log (DS1 Stage A handed its slot back at the commit cap; DS2 Stage A held slot 0 for 26 min at 6 workers).
