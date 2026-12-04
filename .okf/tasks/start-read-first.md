---
type: task
title: 'session.py start prints READ FIRST paths for the task'
description: 'Push the matching concept pages and pitfalls at the agent when it claims a task, instead of hoping it searches for them.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/kb-lookup-tool.md]
touches: [tools/session.py, tools/okf_tasks.py, tools/kb.py, tools/workers.py, .okf/project/task-workflow.md, AGENTS.md]
tags: [workflow, docs, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T07:20:00Z
---

# session.py start prints READ FIRST paths for the task

**Opened (user request, 2026-12-04):** from [docs-lookup-tasks](/tasks/docs-lookup-tasks.md).

**Result (2026-12-04):** `session.py start` (claim, resume and `--dry-run --task`) prints up to four `READ FIRST` lines from `kb.read_first`: `reads:`, best concept, a GemRB bundle page (direct match, else the concept's `GemRB side:` link), one pitfalls line, more concepts; a floor of half the query's weight. Over 132 open tasks: 116 get lines, 50 a GemRB page; `ds2-death-handler-clone-loot` gets object-triggers + the GameScript page, workflow tasks no GemRB page. `okf_tasks.py --check` reports a missing `reads` path; the worker prompt says to open the pages before the first edit. The smoke-run check (pages opened before the first Edit) needs worker runs: [read-first-usage-check](/tasks/read-first-usage-check.md).

## Context
Measured over the 223 worker runs that finished a task (2026-12-01..04, tool calls matched by path): GemRB bundle `D:/Downloads/gemrb/gemrb/.okf` opened in 0 runs; `pitfalls.md` in effectively 0 although the worker prompt names it; GemRB `doc/en` or `gemrb-reference.md` in 11 (4%); GemRB C++ source in 112 (50%, 1,381 calls); dsport's own concepts in 200 (89%), because task files link to them. Agents read what is put in front of them and do not go looking. Workers act reliably on what `session.py start` prints (WORKTREE, VENV, BUILD, BASELINE).

## Approach
- After `BASELINE`, `start` prints up to four lines `READ FIRST <path>[:line] - <title>`: the task's own `reads:` entries first, then matches from `kb.py --for-task` across this bundle, the GemRB bundle and `pitfalls.md` (matching pitfall entries count as one line with their line numbers).
- New optional task field `reads: [path, ...]` (repo paths or absolute paths into the GemRB bundle or `doc/en`): whoever files a task and already knows the relevant page lists it. `okf_tasks.py --check` reports a `reads` path that does not exist.
- AGENTS.md session loop step 1 gains the line; the worker prompt says to open the READ FIRST pages before the first edit.
- Keep it short: no more than four lines, and nothing when no match scores above the matcher's floor (a wrong pointer teaches agents to ignore the line).

## Done when
- `session.py start --dry-run --task ds2-death-handler-clone-loot` (or another open translator task) prints READ FIRST lines that include the object-triggers concept, and a workflow-only task prints none from the GemRB bundle.
- A worker smoke run's log shows the listed pages opened before its first Edit.
