---
type: task
title: 'session.py start: while every build-pool slot is held, prefer a ready task that needs no build'
description: 'A worker that claims a build task while both build-pool slots are held queues behind them; with a no-build task (docs, tools outside the build, art) it works at once. P1-P2 tasks are never skipped.'
status: draft
task_state: done
verify_none: start's task pick is session bookkeeping, which no harness scenario can show; checked on the real ready list with the build-pool slots held and free (Result)
parent: build-pool-wait-log
priority: 3
size: S
depends_on: []
touches: [tools/session.py, tools/buildstamp.py]
tags: [build, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:40:00Z
---

# Prefer no-build tasks while the build slots are full

**Opened (user, 2026-12-11):** item 3 of the build-queue options after [build-pool-machine-semaphore](/tasks/build-pool-machine-semaphore.md); item 1 was [build-pool-wait-log](/tasks/build-pool-wait-log.md).

## Context
- Worker sessions use the 1-hour prompt cache; a worker that waits on a queued build longer than that re-writes its whole context on its next call.
- `buildslots.busy()` counts held slots without taking one. `buildstamp.touched_inputs(touches)` says whether a task's `touches` need a build (`BUILD not needed` in start's output); 41% of task merges since 2026-12-01 changed no build input.

## Approach
1. In `start`, when no task was named and every slot is held, take the first ready free task whose `touches` (non-empty) need no build, instead of the first ready task, unless that first task is P1-P2 (suite fixes, regressions: never pushed back).
2. Print one line saying so (`PREFERRED <slug> ...`), also under `--dry-run` (workers.py asks with a dry run first).
3. `touched_inputs` takes the build-module list once, not per task.

## Done when
With both slots held, `start --dry-run` names a no-build task ahead of a higher-ranked build task, and with a slot free it names the first ready task as before (checked by holding the slots from a scratch process).

## Result (2026-12-12, interactive)
- `session.prefer_no_build(free)` replaces `free[0]` in `start`; `buildstamp.touched_inputs` takes an optional `modules` so the scan builds the module list once.
- Checked on the real ready list (134 ready tasks) from a scratch script, with both slots held by a scratch process and with them free: held, the P3 build task `bafbuild-side-if-instant-writes` gave way to `kb-selftest-ui-journal-fail` (P5, no build) with the `PREFERRED` line; free, the pick stayed `bafbuild-side-if-instant-writes`; the P2 `stage-a-last-good-seed` stayed first in both. (`start --dry-run` itself resumed a parked task first, which comes before any pick.)
