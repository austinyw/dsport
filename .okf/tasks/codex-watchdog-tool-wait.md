---
type: task
title: 'Keep the Codex usage watchdog from timing out during tool execution'
description: 'A command started after its model response had already been metered, killing a worker during ds2_money_batch.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/codex-worker-limits.md]
touches: [tools/codex_limits.py, .okf/project/task-workflow.md]
verify_none: Supervisor only. Replay the interrupted worker and test missing usage and both caps with simulated time.
tags: [process, codex]
---

Long tool execution after a recorded response must not trip the accounting timer. Missing usage and response or spending limits must still stop the session.

**Result** Replayed w1-20261216-220314 with a one-hour wait after the harness command started. Before the fix the watchdog stopped. Afterward usage stayed at 64 responses and USD 1.7266008 without stopping. Workers selftest passed including missing usage and both limits.
