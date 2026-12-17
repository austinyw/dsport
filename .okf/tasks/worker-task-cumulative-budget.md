---
type: task
title: 'Track worker plus verifier spend across resumes against a task-level cap.'
description: 'Track worker plus verifier spend across resumes against a task-level cap.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [tools/workers.py, tools/task_spend.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Track worker plus verifier spend across resumes against a task-level cap.

**Result** Worker and verifier sessions of one task now share a cap over every resume (`--task-budget`, default 3 x `--budget` = $30, or the task file's `budget_usd: N`). `tools/task_spend.py` keeps the ledger; each session gets at most what is left, and under $1 left the task goes to `needs-user` instead of starting another. `codex_limits.py` needed no change: it already enforces the reduced cap it is handed.

Checked with `tools/workers.py --selftest` (worker, verifier and resumed sessions with faked costs: caps 10, 10, 10, 7.5, 4.5, then needs-user, then on again after `budget_usd: 45`; killed sessions; Codex stops) and by pricing 42 real logs of 2026-12-16/17: the 30 that reported a cost match it to the cent, the 12 without one get a metered, estimated or full-cap figure. No live worker was launched with it. A running `workers.py` uses the new code only after a restart.
