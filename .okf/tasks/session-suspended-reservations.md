---
type: task
title: 'Suspend needs-user worktrees while releasing file reservations, then reconcile with main before resume.'
description: 'Suspend needs-user worktrees while releasing file reservations, then reconcile with main before resume.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 1
size: L
depends_on: []
touches: [tools/session.py, .okf/project/task-workflow.md, AGENTS.md]
verify_none: workflow tool only, proven by tools/session.py --selftest (suspend checks)
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Suspend needs-user worktrees while releasing file reservations, then reconcile with main before resume.

The filing script had put a file path in place of this text (title, description and body); it was recovered from the Codex session that filed [workflow-improvement-plan](/tasks/workflow-improvement-plan.md).

**Done when** a needs-user worktree no longer blocks tasks that share its `touches`, it cannot be resumed while another task holds those files, and its resume merges main first.

**Result** `session.py start` marks a claim `suspended` (needs-user committed, clean, idle 15 min) and skips its `touches`. `task_state: open` in the worktree, or an interactive `start --task`, resumes it: refused while a held task overlaps, else main is merged into the branch (a conflict is aborted and printed as `RECONCILE FIRST`). `session.py status` shows the state and blockers. See "Suspended claims" in [Task workflow](/project/task-workflow.md).
- Check: `session.py --selftest` has 11 `suspend:` checks that drive `start` on a throwaway repo (claim, release, overlap, blocked resume, merge, conflict).
- `git status` rewrites the worktree's index, which `last_activity` counts as work and so reset the idle time; the check uses `--no-optional-locks`.
- `tools/okf_tasks.py` needed no change: a suspended slug must stay out of `--ready`, as any claimed one.
