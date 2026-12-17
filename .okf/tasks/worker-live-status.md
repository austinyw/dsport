---
type: task
title: 'Build a live status command showing task, phase, wait reason, usage, builds and tests for every work'
description: 'Build a live status command showing task, phase, wait reason, usage, builds and tests for every worker.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 1
size: M
depends_on: []
touches: [tools/workers.py, tools/worker_status.py, tools/codex_limits.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Build a live status command showing task, phase, wait reason, usage, builds and tests for every worker.

## Result
`tools/worker_status.py` (one snapshot, `--watch`, `--json`), fed by a status file `workers.py` rewrites every 5 s. Codex turns and cost come live from `codex_limits.supervise`. Checks: both `--selftest`s; the reader on the six sessions running on 2026-12-17 (their supervisor predates the status file, so their entries were put on a test board by hand); a real `workers.py` supervisor with a stand-in `claude`. Limits: builds and tests that `workers.py` itself reruns after a refused finish show only as the phase `gating again`.
