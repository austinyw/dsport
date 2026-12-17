---
type: task
title: 'Bound Codex workers and verifiers by model responses and list-price spend'
description: 'User request after the first headless run. Enforce both limits with and without --once.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/codex-usage.md]
touches: [tools/workers.py, tools/codex_limits.py, .okf/project/task-workflow.md, CODEX.md]
verify_none: Worker supervisor only. Exercise limits with synthetic CLI events and a disposable local subprocess.
tags: [process, codex]
generated:
  by: codex
  at: 2026-12-16T21:15:00-05:00
---

Use the existing 220 turns and USD 10 list-price defaults per session. Allow overrides, monitor live usage, stop and report on either cap, and fail closed if accounting is unavailable. Test both worker and verifier paths, one-off and continuous runs. Document response granularity and price assumptions.

**Result** Both modes enforce per-session response and Standard list-price limits on the pinned Codex model. Worker selftest, simulated CLI options, local subprocess stops and replay of the interrupted session usage record passed.
