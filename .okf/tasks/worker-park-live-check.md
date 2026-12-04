---
type: task
title: 'Check the workers stop-and-park path live with 3 workers'
description: 'worker-park-on-stop was checked piece by piece; run 3 workers, create work/workers.stop mid-build and mid-suite, and confirm all park within ~2 min and a fresh workers.py resumes them first.'
status: draft
task_state: proposed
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
