---
type: task
title: 'Validate required reads, task fields and worktree setup before starting model session.'
description: 'Validate required reads, task fields and worktree setup before starting model session.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [tools/workers.py, tools/session.py, tools/okf_tasks.py, tools/worker_preflight.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only, checked by session.py, workers.py and okf_tasks.py --selftest
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Validate required reads, task fields and worktree setup before starting model session.

**Result (claude, 2026-12-17)** An unattended `session.py start`, dry run included, now checks a task before it is claimed or resumed: required fields, `reads:` pages, and whether its worktree and branch can be made or used (`tools/worker_preflight.py`). `workers.py` takes its task from that dry run, so a task that fails is passed over and logged with its reasons, and no model session starts on it. `workers.py --task` now makes the dry run too; before, it started a paid session even for a task that could not be claimed. A `priority` or `wait_runs` that is not a number no longer crashes every start; `okf_tasks.py --check` names it. `session.py preflight` checks the whole board. Rules: "Preflight" in [Task workflow](/project/task-workflow.md). Players notice nothing: worker tooling only.

Checked: 21 new preflight cases in `session.py --selftest` run `start()` on a throwaway git repo (each kind of broken task, leftover branch and folder, wrong branch, missing task file, interactive start not refused); `workers.py --selftest` covers the logging, and `--task` starting no session when refused; `okf_tasks.py --selftest`. On the real board `session.py preflight` checked 470 ready tasks and refused none, and the worker dry run took 4 s. Not run: a live `workers.py` loop with a paid session.
