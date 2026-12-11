---
type: task
title: 'Check the TASK block cut own task-file reads'
description: 'After session.py start began printing the task brief, rerun token_report.py --task-files and see whether own first whole reads (22 M, 53% before) fell.'
status: draft
task_state: proposed
priority: 6
size: S
parent: task-file-read-share
touches: [tools/token_report.py]
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T18:00:00Z
---

# Check the TASK block cut own task-file reads

**Opened (agent, 2026-12-11):** from [task-file-read-share](/tasks/task-file-read-share.md).

## Do
- After about 100 worker runs past the task-file-read-share merge, run `tools/token_report.py --task-files --since <merge date>` and compare with the split in the parent's result (own / first / whole 22.04 M, 52.9% of 41.6 M over 717 sessions).
- If workers still read their own task file whole, look at a few logs for why (the brief cut something they needed, or the prompt line was missed) and propose a fix. The next-largest part was other tasks' files read ranged (21%, mostly Select-String searches); say whether it is worth a task.

## Done when
The before/after numbers are in the result, and a follow-up is filed if own whole reads did not fall.
