---
type: task
title: 'Sessions file follow-up tasks without asking'
description: 'Standing rule for every session and the unattended worker prompt: follow-up work becomes task files in the same commit, never a question; test the needs-user path of tools/workers.py.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/worker-supervisor.md]
touches: [AGENTS.md, .okf/project/task-workflow.md, tools/workers.py]
tags: [workflow, sessions, automation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T13:00:00Z
---

# Sessions file follow-up tasks without asking

## Goal
The user's most common manual step after a session was filing the tasks it found. Make that a standing rule and test the unhappy (needs-user) path of [Unattended worker supervisor](/tasks/worker-supervisor.md).

Result (2026-12-01): AGENTS.md "How to work" has "File follow-up tasks yourself, never ask"; task-workflow step 6 points to it; the worker prompt repeats it and asks for a fourth summary line `filed: <slugs>`. Test task: [Unattended workers for Antigravity?](/tasks/workers-smoke-blocked.md).

## Done when
A worker run on the test task ends `needs-user` with its questions in the task file and files the waiting work as a task depending on it.
