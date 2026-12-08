---
type: task
title: 'session.py finish: refuse a merge while the task file still says in-progress'
description: 'finish merged seven branches whose task file still said task_state: in-progress, leaving them on the board as stalled work after the claim was gone.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/session.py]
tags: [tools, tasks, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# session.py finish: refuse a merge while the task file still says in-progress

## Goal
A task cannot reach main still marked `in-progress`.

## Context
- [board-stale-in-progress](/tasks/board-stale-in-progress.md) found seven merged tasks left at `in-progress`. `start` sets the state in the worktree (`set_in_progress`), and `finish` checks the suite gate but not the task's own `task_state`.
- `finish` already reads the branch's task file for `verify:` / `verify_none:` (receipt.py) and for `needs-user` (workers' verifier), so the check fits there.
- Allowed end states at finish: `done`, `needs-user`, `rejected`, `later` (and `open`/`proposed` for a split-off?). Decide which; at least `in-progress` must be refused, naming the fix (`task_state: done` plus a Result line).

## Done when
`finish` on a branch whose task file says `in-progress` refuses with a message saying to set the state; a selftest or unit check covers it; the existing finish path still merges a `done` task.

## Result (2026-12-08)
- `tools/session.py`: `task_state_gate` runs in `finish` before the follow-up and suite gates. It reads the branch's task file (`git show <branch>:.okf/tasks/<slug>.md`), and `task_state_problem` refuses anything outside `FINISH_STATES` (`done`, `needs-user`, `rejected`, `later`, `open`, `proposed`), so `in-progress`, a missing `task_state` line or an unknown value. It prints `REFUSED task-state <slug>` and exits non-zero, with nothing merged. `--force` does not skip it. A slug with no task file on the branch passes. `open` is allowed because tasks are handed back unfinished (for example `ds2-bafbuild-sequential-if-unroll`, "analysis notes ... back to open").
- `session.py --selftest`: 15 checks, all `ok`. In-progress (LF, CRLF, quoted), missing and unknown states are refused. All six allowed states, CRLF `done` and a missing file pass. Two checks read through `git show`: a done task on HEAD passes, and a missing file passes.
- Real read path: a temporary branch at 4c47e3c8 (this task's own commit, whose task file says `in-progress`) was refused by `task_state_gate` with exit 1, printing `REFUSED task-state finish-requires-done-state` and the message. `board-stale-in-progress` on main (done) passed.
- The merge of this task itself showed the old bug. `finish` was run with main's `session.py`, which did not have the gate yet, and merged the branch while the task file said `in-progress` (0cd15d9d). This commit on main sets it `done`.
- `workers.py` has no handler for the `task-state` kind, so it treats it as an unknown refusal: it logs `FINISH-REFUSED`, appends a finish-refusal note and sets the task `open`. That is acceptable: a worker that reaches finish with a pass verdict but an `in-progress` file needs the state fixed anyway.
- No build and no suite were run: only `tools/session.py` and `.okf` changed, and session.py is not a build input or a GemRB-run tool (`start` printed `BUILD not needed`).
