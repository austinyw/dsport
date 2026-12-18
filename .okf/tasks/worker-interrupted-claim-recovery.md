---
type: task
title: 'Recover a worker immediately after its process exits, preserving task work and avoiding the two-hour'
description: 'Recover a worker immediately after its process exits, preserving task work and avoiding the two-hour orphan delay.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 1
size: M
depends_on: []
touches: [tools/workers.py, tools/session.py, tools/worker_run.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only; checked by session.py --selftest and workers.py --selftest.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Recover a worker immediately after its process exits, preserving task work and avoiding the two-hour orphan delay.

# Result

Done 2026-12-17. `workers.py` keeps a run record per worker run (`tools/worker_run.py`); `session.py start` stores it in the claim and resumes the claim on the next start once the worker is gone, with the worktree untouched. Rules: "Interrupted workers" in `.okf/project/task-workflow.md`.

- `session.py --selftest`, `interrupt:` lines, real processes: a live worker, a live supervisor alone, a live session alone and a surviving child each keep the claim; both dead or an ended run frees it; uncommitted work and HEAD are unchanged after the resume; the 3-worker limit and the missing-record fallback to 2 h.
- `workers.py --selftest` (`selftest_interrupted`): a real session process claims a task, starts a job and exits 3; the job is killed and the claim is resumable when `run_session` returns. `selftest_retry`: a verifier that gave up frees the claim at once, and the next resume runs only the verifier.
- Not tried with a real `claude` worker killed mid-task. Claims made before this change have no record and keep the 2 h rule.
