---
type: task
title: 'session.py finish turns a worker''s open follow-ups into proposed'
description: 'The proposed inbox relies on the worker prompt; make finish (or the guard) check new task files a worker branch adds and set them proposed unless they fix a suite failure.'
status: draft
task_state: proposed
parent: followup-inbox
priority: 3
size: S
depends_on: []
touches: [tools/session.py, tools/workers.py]
tags: [workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# session.py finish turns a worker's open follow-ups into proposed

**Opened (agent, 2026-12-04):** from [followup-inbox](/tasks/followup-inbox.md).

## Context
- followup-inbox made worker follow-ups `task_state: proposed` by the worker prompt (rule 4) and AGENTS.md only; a session that ignores it still puts `open` tasks in the ready queue.

## Approach
- In `session.py finish` (or workers.py before finish), when the session is an unattended worker (`CLAUDE_HEADLESS_WORKER=1`, or the claim records it), list task files the branch adds (`git diff --diff-filter=A main...branch -- .okf/tasks/`) with `task_state: open` and no `suite-fix` tag; set them `proposed` (okf_tasks.set_fields) in a signed commit on the branch before the merge, and print which.
- Needs a marker for the suite-failure exception (a `suite-fix` tag) documented in the worker prompt.

## Done when
A worker branch adding an `open` task without `suite-fix` merges it as `proposed`; one tagged `suite-fix` stays `open`.
