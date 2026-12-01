---
type: task
title: 'session.py start: skip other harnesses'' tasks, reject unknown options'
description: 'session.py start claimed the Gemini-only review task for a Claude Code session, and "start --help" claimed a task instead of printing help.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/session.py, tools/okf_tasks.py, .okf/project/task-workflow.md, .okf/tasks/session-harness-filter.md, .okf/tasks/windows-commit-signing.md, AGENTS.md, CLAUDE.md, GEMINI.md]
tags: [workflow, tooling]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T00:00:00Z
---

# session.py start: skip other harnesses' tasks, reject unknown options

## Goal
`session.py start` never hands a session a task reserved for another harness, and a mistyped option fails instead of claiming work.

**Result (2026-12-01):** tasks carry a harness from their `claude-only`/`gemini-only` tag (`okf_tasks.py`); `start` detects the caller (`--agent`, else `CLAUDECODE` / `ANTIGRAVITY_AGENT` / launched from WSL) and skips the other's tasks for orphan adoption, picking and `--task`. All subcommands reject unknown options and `--help` with the usage and exit 2. New `start --dry-run`. Verified: with `cfg-gui-enhancements` temporarily tagged `gemini-only`, a Claude dry run picked the next task, `--agent gemini` picked it, `--task` refused; `start --help` left the claims file byte-identical. Also covers [session-harness-filter](/tasks/session-harness-filter.md); [windows-commit-signing](/tasks/windows-commit-signing.md) is now tagged `claude-only`.

## Context
Seen 2026-12-01 (chargen-ui-press-coverage session, Claude Code):
- Plain `start` claimed [review-claude-work-gemini](/tasks/review-claude-work-gemini.md), tagged `gemini-only` and marked "do not take in Claude Code / Opus" in its body. The session had to `drop` it by hand. The counterpart [review-gemini-work-claude](/tasks/review-gemini-work-claude.md) has the same problem the other way round.
- `start --help` ignored the unknown option and claimed the next ready task (a second claim for the same session). `session.py` dispatches on `sys.argv[1]` only; `start` does not check the rest.

## Approach
- A tag per harness (`gemini-only`, `claude-only`). `start` learns which harness runs it (an option such as `--agent claude|gemini`, or an env var each harness sets; document it in `CLAUDE.md` / `GEMINI.md` and AGENTS.md's session loop) and skips tasks tagged for the other one. `okf_tasks.py --ready` can show the tag.
- `start`, `finish`, `drop`: unknown options or `-h/--help` print the usage and exit non-zero without claiming.

## Done when
In a Claude Code session, `start` with only the Gemini review task ready claims nothing; `start --help` prints the usage and leaves the claims file unchanged.

## Depends on
- None
