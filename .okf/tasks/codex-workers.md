---
type: task
title: 'Support Codex worker and verifier sessions'
description: 'Support Codex worker and verifier sessions for dsport.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/codex-session-support.md]
touches: [tools/workers.py, .okf/project/task-workflow.md]
verify_none: Project tooling or documentation only, no translated behaviour changes
tags: [process, codex]
generated:
  by: codex
  at: 2026-12-16T20:00:00Z
---

**Result** Worker selftest, dry-run eligibility and mocked launches for both roles passed. No paid sessions launched. Codex uses CLI defaults without Claude spending caps.
