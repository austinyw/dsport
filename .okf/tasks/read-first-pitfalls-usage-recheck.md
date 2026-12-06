---
type: task
title: 'Re-check the READ FIRST pitfalls line after 10 runs that got one'
description: 'Only 1 of 36 worker runs got a pitfalls line by 2026-12-06; once about 10 runs have one, measure again whether it is opened and right, and tune or drop kb.pitfall_hits.'
status: draft
task_state: proposed
parent: read-first-pitfalls-usage
priority: 4
size: S
touches: [tools/kb.py, .okf/project/task-workflow.md]
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Re-check the READ FIRST pitfalls line after 10 runs that got one

**Opened (agent, 2026-12-06):** from [read-first-pitfalls-usage](/tasks/read-first-pitfalls-usage.md).

## Context
`read_first_usage.py --since 2026-12-05T11:52:32 --runs` found 1 pitfalls line in 36 worker runs (opened and right).
18 of 212 open tasks get one, so it takes many runs to collect a sample.

## Approach
- Run `tools/read_first_usage.py --since 2026-12-05T11:52:32 --runs` once its `pitfalls lines` count is about 10.
- For each run, check whether the bullet was opened before the first edit and fit the task.

## Done when
- The numbers are in `.okf/project/task-workflow.md` ("Taking a task"), and `kb.pitfall_hits` is kept, tuned or dropped.
