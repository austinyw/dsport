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
verify_none: Tooling only, no game change. Checked by tools/worker_report.py --selftest and tools/progress.py --selftest.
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
- After verifier fail 1: `progress.write()` now adds the worker figures itself, so every caller, the `okf_tasks.py` board write included, keeps the worker graphs (`okf_tasks.py` needed no change). An error in `worker_report` is printed and costs only the worker graphs. New `tools/progress.py --selftest` runs `okf_tasks.write_index` into a temporary folder and checks the worker rows and models, and the board line and task counts when `worker_report` fails; it fails with the worker step taken out. With the real logs the same board write gives 4 models and 12 worker rows of 24 (the verifier had found none). It adds about 0.3 s to a board write.

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: The worker charts on the progress page are wiped by every board write in the main checkout. `tools/okf_tasks.py:220-222` (`write_index`) calls `progress.build_rows(...)` and then `progress.write(rows)` without `add_workers`, so `progress-data.js` is rewritten with `models: []` and no `w_*`/`usd_*` fields, and the four new charts stay empty until someone runs `tools/progress.py` by hand. This contradicts the page's own note that the data is also refreshed by every `okf_tasks.py` board write, and the statements in `progress.md` and `task-workflow.md` that the page shows these graphs. Fix it by making the board-write path include the worker figures, for example by having `write()` add them itself or by having `okf_tasks.py` use `progress.run()`. Keep a failure in `worker_report` from costing the board its progress line or the page its other data. Add an automated check that the board-write path yields worker rows and models, and add `tools/okf_tasks.py` to `touches` if you change it.

- check-done-when: fail - The CLI report works (selftest ok, 393 passes and 187 fails/refusals match `summary.log`), but the claimed progress-page graphs lose all their data on the board-write path (reproduced: `models []`, 0 worker rows, against 4 models and 12 rows from `progress.run()`).
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty, so no scenario is new or changed.
- check-loosened: n/a - The branch changes nothing under `tests/`, so no expect, wait or timeout was touched.
- check-todo-delta: n/a - This is not a translator task; the diff touches only `worker_report.py`, `progress.py` and `.okf` files.
- check-followups: pass - The branch files no new task; under `.okf/tasks/` it changes only its own task file and the generated index.
