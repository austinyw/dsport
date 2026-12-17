---
type: task
title: 'Record durable phase heartbeats and meaningful progress timestamps for active workers.'
description: 'Record durable phase heartbeats and meaningful progress timestamps for active workers.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [tools/workers.py, tools/worker_status.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Record durable phase heartbeats and meaningful progress timestamps for active workers.

## Result
`workers.py` appends each worker's phase changes, a heartbeat per minute while it is active, and its last meaningful progress to `work/worker-logs/phases-<start>-<pid>.log`, kept after the run; `worker_status.py` shows the progress age and `--history [TASK]` the timeline. Checks: both `--selftest`s (progress rules, heartbeat timing, an unreadable log); the log reader on the 150 newest session logs without an error; one real session log replayed (18 min, 21 records, longest stretch without progress 8.7 min); a real `workers.py` supervisor with a stand-in `claude`, once ended and once killed (its history and last phase stayed readable, repeated polling did not move the progress time). Codex events carry no time, so its progress is stamped when seen (within 15 s); Codex was checked in neither the replay nor the supervisor run. Restart `workers.py` to use it.
