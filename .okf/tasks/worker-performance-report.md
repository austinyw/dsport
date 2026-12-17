---
type: task
title: 'Report task duration, retries, verification results, build time and model usage trends.'
description: 'Report task duration, retries, verification results, build time and model usage trends.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 3
size: M
depends_on: []
touches: [tools/worker_report.py, tools/progress.py, .okf/project/task-workflow.md, .okf/project/progress.md]
verify_none: Tooling only, no game change. Checked by tools/worker_report.py --selftest.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Report task duration, retries, verification results, build time and model usage trends.

**Result** (2026-12-17) `tools/worker_report.py` prints all five trends per day or week from the logs `workers.py` and the builds already write, back to 2026-12-01 (build times from 2026-12-17, when they were first recorded); `tools/progress.py` draws the main ones on the progress page. `workers.py` needed no change.
- Checks: `worker_report.py --selftest`; on the real logs the verdict counts equal the labels in `summary.log` (393 passes, 187 fails and refusals), dollars from `summary.log` ($2594.28) and from the session logs' per-model figures ($2594.20) agree, and one task added up by hand (`gap-cond-money-batch-multiply`: 460.1 min, $6.86) matches. The page was rendered in headless Edge.
- First reading, by week from 2026-11-30, 2026-12-07 and 2026-12-14: median work per finished task 30, 40 and 24 min; needing a retry 14%, 23% and 25%; first verdict a pass 85%, 86% and 76% (the last week has only 33 judged tasks).
- Limits: a session killed with its supervisor has no `summary.log` line and is not counted; `workers.py` started logging gate runs too recently for any to show yet.
