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
- Check: `session.py --selftest` has 17 `suspend:` checks that drive `start` on a throwaway repo (claim, release, overlap, blocked resume, merge, conflict, answer before a saved mark, blocked orphan).
- Verifier fail 1 fixed: (1) `answered_unmarked` marks an `open` claim whose last other committed state since its last resume is `needs-user`, so it resumes at once through `reconcile` even if no `start` ran before the answer; (2) the orphan branch of `start` skips a marked claim while `blockers()` is not empty, and `status` names them. With either fix taken out, the selftest fails.
- `git status` rewrites the worktree's index, which `last_activity` counts as work and so reset the idle time; the check uses `--no-optional-locks`.
- `tools/okf_tasks.py` needed no change: a suspended slug must stay out of `--ready`, as any claimed one.

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: (1) The suspended mark is saved only by a non-dry `start`, while `status` sets it in memory and tells the user "suspended, files released ... set task_state: open there to resume". If the user answers before any `start` has run, the claim is never marked: `start --task` refuses it as held, plain `start` does not resume it, and after 2 h it is resumed as an orphan without merging main, which breaks "its resume merges main first" and the documented "the next start resumes it at once". Persist the mark when `status` reports it, or detect an answered needs-user claim without a saved mark (for example from the branch's committed needs-user state), so that it resumes promptly and goes through reconcile. (2) The orphan branch of `start` does not check `blockers()` for a claim that still carries the `suspended` mark, so one whose worktree state is no longer needs-user/open (for example in-progress) is resumed while another task holds its files; apply the blockers check there too. Add a selftest check for each case.

- check-done-when: fail - `session.py --selftest` gives rc=0 with all 11 suspend checks ok, but in my probe a needs-user claim answered before any `start` saved its mark was resumed 3 h later with "main merged: False", and a suspended claim set to in-progress was resumed while `n` held the same file.
- check-scenarios: n/a - `git diff main...HEAD --stat` shows no change under tests/, and the task is workflow tooling only.
- check-loosened: pass - `git diff main...HEAD --stat -- tests/` is empty, so no expect, wait or timeout changed.
- check-todo-delta: n/a - the branch changes only tools/session.py, AGENTS.md and .okf files, with no translator or script patches.
- check-followups: pass - the branch files no new tasks; in .okf/tasks/ it changes only its own task file and the regenerated index.md.
