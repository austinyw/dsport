---
type: task
title: 'Check the workers stop-and-park path live with 3 workers'
description: 'worker-park-on-stop was checked piece by piece; run 3 workers, create work/workers.stop mid-build and mid-suite, and confirm all park within ~2 min and a fresh workers.py resumes them first.'
status: draft
task_state: done
parent: worker-park-on-stop
priority: 3
size: S
depends_on: []
touches: [tools/workers.py, tools/session.py, tools/hooks/claude_guard.py]
tags: [workers, harness-infra, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:00:00Z
---

# Check the workers stop-and-park path live with 3 workers

**Opened 2026-12-04** from [worker-park-on-stop](/tasks/worker-park-on-stop.md): its code was tested in parts (job detection and kill on a fake `harness.py`, park/status/finish refusal/resume on its own claim), not as a whole with live `claude -p` workers, which costs three sessions.

## Done when
With `workers.py -n 3` running (at least one session mid-build, one mid-suite), `New-Item work/workers.stop` leaves no `claude -p` running within ~2 min; summary.log shows `PARKED` for each; `session.py status` shows each claim parked with a `SESSION.md` in its worktree; after removing the stop file, a fresh `workers.py -n 3` resumes those worktrees first (`RESUME <slug> (parked)`).
Needs the user's go-ahead for the cost (interactive session, user watching).

## Needs the user (2026-12-04)
An unattended worker claimed this task. It cannot run it: the check starts three more `claude -p` sessions (workers may not spawn sessions, and the cost needs your go-ahead), and it has to be watched while `work/workers.stop` is created mid-build and mid-suite. Nothing was run.
- **Question**: run it yourself in an interactive session? Steps: start `.venv/Scripts/python.exe tools/workers.py -n 3` in a separate window; wait until `session.py status` shows one claim building (`build_game.py`) and one running `harness.py --all`; `New-Item work/workers.stop`; within ~2 min check that no `claude` process is left, that `summary.log` has a `PARKED` line for each worker, and that `session.py status` lists each claim as parked with `SESSION.md` in its worktree; `Remove-Item work/workers.stop`; start `workers.py -n 3` again and check that its first lines are `RESUME <slug> (parked)`.
- Or reject it, if the piece-by-piece checks in [worker-park-on-stop](/tasks/worker-park-on-stop.md) are enough.
- Until then, keep this task `needs-user` so no worker claims it again: a task whose Done-when needs the user watching should not be `open`.

## Result (user, 2026-12-04)
The user created `work/workers.stop` during a live worker session earlier on 2026-12-04: the workers parked "very fast". That is the live check; together with the piece-by-piece checks in [worker-park-on-stop](/tasks/worker-park-on-stop.md) it is enough. Closed by the user.
