---
type: task
title: 'Park the Gemini-only review task as needs-user'
description: 'session.py start kept handing review-claude-work-gemini to Claude Code sessions; the user parked it as needs-user until harness filtering exists.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [.okf/tasks/review-claude-work-gemini.md, .okf/tasks/session-start-agent-filter.md]
tags: [workflow, tasks]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T01:30:00Z
---

# Park the Gemini-only review task as needs-user

## Goal
Future sessions stop picking [review-claude-work-gemini](/tasks/review-claude-work-gemini.md) (user instruction, 2026-12-01).

Result: its `task_state` is `needs-user` with the question in its body, so `session.py start` no longer offers it (only `ready` tasks are picked; `--task` still starts it on purpose). Two stray claims on it were dropped (no commits, no SESSION.md). The real fix is filed as [session-start-agent-filter](/tasks/session-start-agent-filter.md).

## Done when
`okf_tasks.py --ready` no longer lists review-claude-work-gemini.

## Depends on
- None
