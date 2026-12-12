---
type: task
title: 'Review how sessions use the gemrb-live MCP server, then extend or leave it'
description: 'After 30 worker runs, count gemrb-live calls in the session logs, list the questions they answered and where they fell short, and decide which extensions (equip into a slot, snapshot/restore, compile a test BAF) are worth building.'
status: draft
task_state: open
parent: gemrb-live-mcp
priority: 5
size: S
depends_on: [/tasks/workers-gemrb-live.md]
wait_runs: 30
wait_since: '2026-12-12 02:45:00'
touches: [.okf/testing/gemrb-library-mode.md]
tags: [mcp, harness, review]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T07:45:00Z
---

# Review how sessions use the gemrb-live MCP server, then extend or leave it

## Why
The [gemrb-live-mcp](/tasks/gemrb-live-mcp.md) verdict ("keep") rests on three questions asked during the pilot.
Its possible extensions should be built only if real use asks for them.

## Do
- Count `mcp__gemrb-live__*` tool calls in the worker logs (`work/worker-logs/`) and Claude Code session transcripts
  since the wait started; per call kind, and per task.
- List the questions answered with it, and where a session gave up on it and wrote a scenario or read C++ instead
  (and why: a missing tool, a crash, logic-only limits).
- Recommend, with those numbers: which extensions to build (each as its own task), or none.

## Done when
The counts, examples and recommendation are in this file, and any extension picked is filed as a task.
