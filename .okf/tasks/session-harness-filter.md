---
type: task
title: 'session.py start skips tasks meant for the other harness'
description: 'A plain `session.py start` claims the first ready task even when it is marked Gemini/Antigravity-only (or Claude Code-only); the session then has to drop it and name another task by hand.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/session.py, tools/okf_tasks.py, .okf/project/task-workflow.md]
tags: [workflow, tools, session]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T00:30:00Z
---

# session.py start skips tasks meant for the other harness

## Goal
**Result (2026-12-01):** done as part of [session-start-agent-filter](/tasks/session-start-agent-filter.md) (duplicate task).
`session.py start` with no task never claims a task that the calling harness must not take.

## Context
- 2026-12-01: a Claude Code session's `start` claimed [review-claude-work-gemini](/tasks/review-claude-work-gemini.md) (P2, the first ready task, "Gemini/Antigravity only"); it had to `drop` it and `start --task` the next one by hand. Every Claude session hits this until that task is done.
- The restriction is only free text plus a `gemini-only` tag; [windows-commit-signing](/tasks/windows-commit-signing.md) says "Claude Code only" in its description with no tag.
- Session loop: `AGENTS.md`; claims: [Task workflow](/project/task-workflow.md).

## Approach
- A frontmatter field (e.g. `harness: gemini` / `harness: claude`) or the tags `gemini-only` / `claude-only`; tag the two existing tasks.
- `session.py start` learns the caller's harness (`--harness`, or detection: WSL Linux python = Antigravity, Windows = Claude Code; document it in `CLAUDE.md` / `GEMINI.md`) and skips the others' tasks; `okf_tasks.py --ready` shows the restriction.

## Done when
On Windows, `session.py start` with the Gemini-only task first in the ready list claims the next task instead.

## Depends on
- None
