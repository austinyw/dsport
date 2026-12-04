---
type: task
title: 'workers.py verifier on Gemini (Antigravity)'
description: 'task-verifier wired only `--verifier claude`; the task asked for the harness that did not write the task (Gemini for Claude workers) as the default verifier.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/task-verifier.md]
touches: [tools/workers.py, .okf/project/task-workflow.md]
tags: [workflow, testing, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# workers.py verifier on Gemini (Antigravity)

**Opened (agent, 2026-12-04):** follow-up of [task-verifier](/tasks/task-verifier.md).

## Context
- task-verifier asked for `--verifier claude|gemini`, default the harness that did not write the task. workers.py only launches `claude -p`; there is no headless Gemini/Antigravity invocation in the repo, so only `claude` was wired (`verify()` calls `launch()`).

## Approach
1. Find the headless command for Antigravity/Gemini (prompt on stdin, final text parseable, a turn or cost cap, cwd = the task worktree, no file edits) and how its hooks/guard apply.
2. Add a `launch_gemini()` beside `launch()` and `--verifier gemini`; reuse `VERIFY_PROMPT`, `fields_of` and `record_fail` unchanged.

## Done when
`workers.py --task <slug> --verifier gemini` sends back a smoke task whose scenario only reads back its own SetGlobal (summary.log `VERIFY-FAIL`).
