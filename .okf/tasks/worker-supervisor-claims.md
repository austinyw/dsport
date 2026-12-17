---
type: task
title: 'Move task claim, worktree setup, finish and merge orchestration from model prompts to supervisor.'
description: 'Move task claim, worktree setup, finish and merge orchestration from model prompts to supervisor.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: L
depends_on: []
touches: [tools/workers.py, tools/session.py, tools/hooks/claude_guard.py, AGENTS.md, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Move task claim, worktree setup, finish and merge orchestration from model prompts to supervisor.

**Result (2026-12-17)** `workers.py` now runs `session.py start`, `finish` and `park` itself; `session.py` needed no
change. `claim_task` claims or resumes before any session is paid for, and the session starts in its worktree with
start's output in its prompt (Codex starts in main with the worktree as workdir). `land` gates and merges a
`needs-user` task, and a `done` one with `--verifier off`; `park` parks. The prompt and the guard hook's stop and
turn-budget notes no longer ask the model to do any of it. `finish` run by the supervisor now also sets a worker's
`open` follow-ups to `proposed`; before, that only happened when the worker session ran it.

Checked: `workers.py --selftest` passes. Its new `selftest_claims` drives the real `session.py` in a throwaway repo
with a stand-in for the model: done merged, needs-user merged, a report that disagrees with the committed state sent
back, failed kept and resumed, parked and resumed, verified merge, nothing free. `claude_guard.py --selftest` passes.
Not checked: a live model session, since a worker may not start a nested `claude -p`. Players notice nothing (tooling).
Running supervisors keep the old code until they are restarted.
