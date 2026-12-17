---
type: task
title: 'Use automatic approval review for Codex and stop on permission failures'
description: 'Headless Codex sessions cannot ask a human to approve Git claim lock creation. Repeated NO-TASK sessions waste usage.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/codex-worker-limits.md]
touches: [tools/workers.py, .okf/project/task-workflow.md]
verify_none: Supervisor only. Verify CLI arguments, permission failures, launch interlock and genuine claim races with local tests.
tags: [process, codex]
generated:
  by: codex
  at: 2026-12-16T21:51:00-05:00
---

Use automatic review with workspace-write. Stop launching sessions on unrecovered permission failures without disturbing unrelated supervisors. Check the three worker reports from 2026-12-16.

**Result** Both Codex roles use --approve-for-me. All three archived failures matched. A three-worker replay stopped after one launch with exit 77. Selftests cover CLI arguments, a real queue race classification and a waiting worker. No live model session started.
