---
type: task
title: 'Report Codex token usage and available costs'
description: 'Report Codex token usage and available costs for dsport.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/codex-workers.md]
touches: [tools/workers.py, .okf/project/task-workflow.md]
verify_none: Project tooling or documentation only, no translated behaviour changes
tags: [process, codex]
generated:
  by: codex
  at: 2026-12-16T20:00:00Z
---

**Result** Worker selftest passed with synthetic CLI usage, absent and reported prices and Claude formatting. Watch handles Codex terminal events.
