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
touches: [tools/workers.py, tools/worker_status.py, tools/worker_report.py, tools/session.py, tools/hooks/claude_guard.py, AGENTS.md, .okf/project/task-workflow.md]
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

**Result, verifier fail 1 fixed (2026-12-17)** `worker_status.py` `phase_of` takes the task from the supervisor entry's slug, so a session without a `CLAIMED` line reads or edits instead of claiming; `workers.py` writes `slug: <slug>` in every worker summary line (ERROR with no JSON result, NO-SUMMARY, INVALID-RESULT), so `worker_report.py` counts their dollars for the task. Checked: new selftest cases with logs that have no `CLAIMED` line; `worker_status.py`, `worker_report.py` and `workers.py --selftest` all pass.

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: Two tools still depend on the session log containing the `CLAIMED`/`RESUME` line that `session.py start` printed, and worker sessions no longer run it. (1) `tools/worker_status.py:437` `phase_of` returns `claiming` when `log['slug']` is empty, so every working session without a running job shows as `claiming` instead of reading or editing; use the supervisor entry's slug (`w.get('slug')`) or drop that branch, since the supervisor now sets its own `claiming` phase. (2) `tools/worker_report.py` `add_usage` takes the slug of a session without a report (ERROR, NO-SUMMARY) from that line, so its dollars and rerun are no longer counted for the task; have `run_task` write the claimed slug in those `summary.log` lines in a form `worker_report.py` parses (`: slug: <slug>`), including the "no JSON result" line, or read it from the spend ledger. Add a selftest case for each with a log that has no `CLAIMED` line, and add the changed files to `touches`.

- check-done-when: fail - Claim, worktree setup, gate, merge and park do run in `workers.py` (`workers.py --selftest` rc=0, and my logged `selftest_claims` run showed CLAIMED, MERGED, PARKED and RESUME through the real `session.py`), but moving the claim breaks `worker_status.py`, which now reports an editing session as `claiming`, and `worker_report.py`, which loses the task of a session that ended without a report.
- check-scenarios: n/a - The branch changes no file under tests/ (`git diff main...HEAD --name-status` lists six docs and tools files).
- check-loosened: pass - `git diff --stat main...HEAD -- tests` is empty, so no expect, wait or timeout was changed.
- check-todo-delta: n/a - This is a supervisor tooling task with no translator or script patch changes.
- check-followups: pass - The branch adds no task files; only the task's own file and the board index changed in .okf/tasks/.
