---
type: task
title: 'Check that workers open the READ FIRST pages before their first edit'
description: 'After 20 worker runs with READ FIRST lines, count how often a listed page is opened before the first Edit, and tune kb.FLOOR or the order if not.'
status: draft
task_state: done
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

## Outcome (2026-12-04)
- New `tools/read_first_usage.py` (reuses `doc_usage.norm`/`text_of`): READ FIRST lines from the `session.py start` result, opened = a tool call naming the path before the first Edit/Write. 40 runs with READ FIRST lines (of 48 logs since `wait_since`): 24 opened at least one before the first edit. Best concept 21/40 before, GemRB page 0/10, further concepts 8/54, no `reads:` or pitfalls lines at all. Only 1 run used the OKF MCP tools, so path matching misses little. Counts written next to the READ FIRST bullet in task-workflow.md.
- Tuning: further concepts need `kb.FLOOR_MORE` = 0.7 (the opened ones matched at 0.75+). Samples, before -> after: read-first-usage-check 4 lines -> 1 (task-workflow; dropped working-rules 0.69, gemrb-upstream-mrs 0.6, translator-internals 0.51); ds1-scroll-learning-int 4 -> 1 (character-rules); drmtxt2-override-remove 4 -> 2; combat-bmp-hit-die-frames unchanged (4).
- Follow-ups (proposed): read-first-pitfalls-line (the pitfalls line can never fire), read-first-gemrb-page (GemRB page never opened).
