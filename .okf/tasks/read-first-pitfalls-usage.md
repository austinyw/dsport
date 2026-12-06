---
type: task
title: 'Check whether workers open the new READ FIRST pitfalls line'
description: 'After about 40 worker runs, measure with read_first_usage.py whether the pitfalls line (kb.pitfall_hits) is opened and right; consider phrase matching for tasks named by common words.'
status: draft
task_state: done
parent: read-first-pitfalls-line
priority: 3
size: S
touches: [tools/kb.py, tools/read_first_usage.py, .okf/project/task-workflow.md]
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Check whether workers open the new READ FIRST pitfalls line

**Result (2026-12-06):** 1 pitfalls line in 36 worker runs since the merge, opened before the first edit and right; 18 of 212 open tasks get one (7 of 9 checked on point). Rule kept; numbers in task-workflow.md "Taking a task".

**Opened (agent, 2026-12-05):** from [read-first-pitfalls-line](/tasks/read-first-pitfalls-line.md).

## Context
`kb.pitfall_hits` (2026-12-05) gives 18 of 228 open tasks a pitfalls line, including title phrases such as
`click-offscreen-flaky-j8` ("click: the target is off screen" -> bullets 78/79/81).

## Approach
- `tools/read_first_usage.py --since <merge time> --runs` over about 40 runs: how often the pitfalls line is
  printed, opened before the first edit, and pointed at a useful bullet.

## Done when
- Usage numbers for the pitfalls line in `.okf/project/task-workflow.md`, and the rule kept, tuned or dropped.
