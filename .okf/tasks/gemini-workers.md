---
type: task
title: 'Gemini unattended workers'
description: 'Let tools/workers.py (or a sibling) run headless Antigravity sessions with --agent gemini, once the user has named the headless command.'
status: draft
task_state: open
priority: 9
size: S
depends_on: [/tasks/workers-smoke-blocked.md]
touches: [tools/workers.py, GEMINI.md, .okf/project/task-workflow.md]
tags: [workflow, sessions, automation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T13:30:00Z
---

# Gemini unattended workers

## Goal
Once [Unattended workers for Antigravity?](/tasks/workers-smoke-blocked.md) has the user's answers (whether to run Antigravity unattended, and its headless one-prompt command and output format), add a Gemini worker mode: poll `session.py start --dry-run --agent gemini`, run the headless Antigravity command with a prompt adapted to GEMINI.md (WSL paths, `git.exe -C`, signed WSL commits, `< /dev/null`, `manage_task kill` before `finish`), parse the four summary lines, and document it in GEMINI.md and task-workflow.md.

## Done when
`workers.py --agent gemini --task <slug> --once` (or the chosen equivalent) runs one task end to end from the main checkout and logs its result in `work/worker-logs/summary.log`.
