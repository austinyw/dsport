---
type: task
title: 'workers.py: check the committed task_state before the verifier, not at finish'
description: 'A worker that ends "outcome: done" but left task_state: done in its committed task file gets a full verifier run and is then refused by finish (ds2-dscombat, 2026-12-10). Check the branch''s task file right after the worker session and before the verifier, and say so in the worker prompt.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/workers.py, .okf/project/task-workflow.md]
tags: [workers, harness-infra]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:00:00Z
---

# workers.py: check the committed task_state before the verifier

**Opened (user, 2026-12-10):** "why don't they mark them as complete before moving to verify?"

## What happened (ds2-dscombat, 2026-12-10)
- Worker w4 finished the work, committed it (32f14b2d: two scenarios, a Result section) and ended with `outcome: done`, but the committed task file still said `task_state: done` (it never flipped the line).
- `workers.py` takes `outcome: done` from the session's closing lines (`run_session`, `fields_of(..., SUMMARY)`) and starts the verifier without reading the task file. The verifier's checklist (`VERIFY_CHECKS`: done-when, scenarios, loosened, todo-delta, followups) has no task-state check, so it passed ($0.39).
- `session.py finish` then refused it (`REFUSED task-state`, the gate from [finish-requires-done-state](/tasks/finish-requires-done-state.md)), and `handle_finish_refusal` set it back to `open`: the finished work now waits for another worker to resume it as an orphan.
- The same slip merged seven in-progress branches before that gate existed (finish-requires-done-state). The worker prompt's `FINISH_RULE` says "Commit everything" but never "set `task_state: done`"; that is only in AGENTS.md step 2.

## Do
1. After a worker session reports `outcome: done`, read the task file at the branch HEAD (`git show <branch>:.okf/tasks/<slug>.md`, as `session.py`'s `task_state_problem`). If it is `in-progress` and the worktree is clean, set `task_state: done` and commit (`docs(tasks): <slug>: task_state done (worker said done)`); the verifier still judges the work. If the outcome is not `done`, leave it.
2. `FINISH_RULE`: add "set `task_state: done` in the task file and commit it" before "Commit everything".
3. Optionally a `check-task-state` line in the verifier checklist.
4. `--selftest`: a done-outcome branch left in-progress gets flipped before the verifier; a needs-user outcome is not touched.
5. Unstick `ds2-dscombat`: its work is done; with this in place a resume reaches the verifier again (or flip it by hand and finish).

## Done when
`workers.py --selftest` covers the flip, and a worker run whose session forgets the line reaches the verifier and merges without a finish refusal.

## Result
- `workers.py`: `flip_done_state(wt, slug)` runs in `verify()` before the verifier prompt: task file at the branch HEAD says `in-progress` and no tracked change is uncommitted -> `task_state: done` (CRLF kept), commit `docs(tasks): <slug>: task_state done (worker said done)`, summary.log `STATE-FLIPPED`. Any other state, a missing file or a dirty worktree: untouched. `verify()` only runs on a `DONE` outcome, so needs-user/failed sessions never reach it.
- `FINISH_RULE` now says: set `task_state: done` (and a Result line) and commit it, before the rest.
- `--selftest`: flip on a CRLF in-progress file, no flip for needs-user / missing / dirty worktree / a second call; `workers.py selftest: ok`.
- Step 3 (verifier `check-task-state`) skipped: the flip makes it redundant.
- Step 5: `ds2-dscombat` is `task_state: open` on its branch (11e35249, set by the finish refusal), claim and worktree kept; the next `start` resumes it as an orphan under the new FINISH_RULE, and the flip covers a resume that forgets. Not touched here (another task's claim).
- Not yet seen live: a real worker run that forgets the line and reaches the verifier (the Done-when's second half); the first such run will log `STATE-FLIPPED`.
