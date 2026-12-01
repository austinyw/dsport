---
type: task
title: 'Unattended worker supervisor'
description: 'tools/workers.py runs N headless Claude Code sessions that each take one task off the board, then exit, in a loop.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/workers.py, AGENTS.md, CLAUDE.md, .okf/project/task-workflow.md]
tags: [workflow, sessions, automation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Unattended worker supervisor

## Goal
The user opened X Claude sessions by hand, told each to start a task and `/clear`ed it after the task (or had it save blockers). Automate that loop.

Result (2026-12-01): `tools/workers.py -n N` runs N workers; each runs `claude -p` (fresh context per task, `--permission-mode auto`) for one task through the AGENTS.md session loop, a blocker becomes `needs-user`, and idle workers poll `session.py start --dry-run` every 15 min. Documented in [Task workflow](/project/task-workflow.md) ("Unattended workers"). Smoke test: [workers-smoke](/tasks/workers-smoke.md).

## Done when
One worker runs a tiny task end to end (claim, commit, finish) and logs a one-line summary.
