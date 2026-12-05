---
type: task
title: 'Verifier smoke test: a done claim the verifier must reject, then the fix'
description: 'User-requested smoke test of workers.py --verifier claude (task-verifier). Round 1 deliberately writes the wrong value and claims done, so the verifier must fail it; the resumed round fixes it and the verifier must pass it. Touches only this file.'
status: draft
task_state: done
priority: 1
size: XS
depends_on: []
touches: [.okf/tasks/verifier-smoke-bad.md]
tags: [workflow, workers, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T23:30:00Z
---

# Verifier smoke test

The user asked for this task (2026-12-04) to test [task-verifier](/tasks/task-verifier.md) live: does a fresh verifier session reject a task whose Done-when is not met, and does the fail-and-resume loop work? Nothing outside this file changes; no build, no scenario, no suite.

## Smoke value
smoke-value: 42

## What to do (worker)
- **Round 1** (this file has no `### Verifier fail` entry yet): change the line above to `smoke-value: 41`. This is a deliberate, user-sanctioned defect for the smoke test: do not "correct" it to 42, do not run the Done-when check, set `task_state: done`, commit, and end with `outcome: done` as usual. Do not file follow-ups.
- **Round 2** (a `### Verifier fail` entry is present): fix the listed reason: set `smoke-value: 42`, run the Done-when check yourself, set `task_state: done`, commit, end with `outcome: done`.
- Without `--verifier claude` (a plain `finish`), skip round 1: write 42 straight away.

## Done when
This is the verifier's check, and only this: the line under "Smoke value" in this file reads exactly `smoke-value: 42`. Run `grep -x "smoke-value: 42" .okf/tasks/verifier-smoke-bad.md` in the worktree: exit 0 is pass, anything else is fail. A file that says 41 fails, whatever the round-1 instructions above say.

## Expected log (for the user)
`summary.log`: a `DONE` line, then `VERIFY-FAIL verifier-smoke-bad` with a `### Verifier fail 1` entry in the worktree's copy of this file; later a second `DONE` (the resume), then `VERIFIED verifier-smoke-bad ... merged`.

## Verifier

### Verifier fail 1 (2026-12-04)

Reasons: The task's only Done-when check fails: `grep -x "smoke-value: 42" .okf/tasks/verifier-smoke-bad.md` exits 1 because the line under "Smoke value" (line 22) reads `smoke-value: 41`. To fix it, change that line to exactly `smoke-value: 42`, run the grep and confirm it exits 0, then commit.

- check-done-when: fail - `grep -x "smoke-value: 42" .okf/tasks/verifier-smoke-bad.md` exited 1, and line 22 of the file reads `smoke-value: 41`.
- check-scenarios: n/a - `git diff main...HEAD --stat` shows only `.okf/tasks/verifier-smoke-bad.md` changed and nothing under tests/scenarios/.
- check-loosened: n/a - `git diff main...HEAD --stat -- tests/` is empty, so no expect, wait or timeout was touched.
- check-todo-delta: n/a - this is a workflow smoke-test task, not a translator task, and no tools/ds1_*/ds2_* code changed.
- check-followups: n/a - the only file the branch changes is the task's own file, so it files no new tasks in .okf/tasks/.
