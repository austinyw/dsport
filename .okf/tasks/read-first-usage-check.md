---
type: task
title: 'Check that workers open the READ FIRST pages before their first edit'
description: 'After 20 worker runs with READ FIRST lines, count how often a listed page is opened before the first Edit, and tune kb.FLOOR or the order if not.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/start-read-first.md]
touches: [tools/kb.py, tools/workers.py]
tags: [workflow, docs, audit]
wait_runs: 20
wait_since: '2026-12-04 12:30:00'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:30:00Z
---

# Check that workers open the READ FIRST pages before their first edit

**Opened (agent, 2026-12-04):** split from [start-read-first](/tasks/start-read-first.md): its second "Done when" needs worker runs made after it merged.

## Context
`session.py start` now prints up to four `READ FIRST <path>[:line] - <title>` lines (`kb.read_first`), and the worker prompt (`tools/workers.py`) says to open them before the first edit. Before the change: GemRB bundle opened in 0 of 223 runs, `pitfalls.md` in effectively 0.

## Approach
- For each worker log in `work/worker-logs/` made after `wait_since`: take the READ FIRST paths from the `session.py start` tool result, and check whether a Read/Grep of each comes before the first Edit/Write. `tools/doc_usage.py` already matches tool calls by path; extend it or reuse its parsing.
- Report: share of runs that open at least one listed page before the first edit, per line kind (reads, concept, GemRB page, pitfalls). Also note lines that were opened and then judged irrelevant, if the log shows it.
- If a kind is mostly ignored or mostly wrong: raise `kb.FLOOR`, drop that kind, or reword the prompt line.

## Done when
- The counts are written into `.okf/project/task-workflow.md` next to the READ FIRST bullet, and any tuning is committed with before/after `kb.py --read-first` samples.
