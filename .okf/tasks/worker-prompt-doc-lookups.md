---
type: task
title: 'Worker prompt and AGENTS.md: doc lookups are not the reading to avoid'
description: 'The prompt says spend on the task not on reading and AGENTS.md says keep token use down; exempt targeted doc lookups so the cost rules stop arguing against the docs.'
status: draft
task_state: open
priority: 2
size: S
depends_on: [/tasks/kb-lookup-tool.md]
touches: [tools/workers.py, AGENTS.md, .okf/project/working-rules.md]
tags: [workflow, docs, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T07:20:00Z
---

# Worker prompt and AGENTS.md: doc lookups are not the reading to avoid

**Opened (user request, 2026-12-04):** from [docs-lookup-tasks](/tasks/docs-lookup-tasks.md).

## Context
Measured over the 223 worker runs that finished a task (2026-12-01..04, tool calls matched by path): GemRB bundle `D:/Downloads/gemrb/gemrb/.okf` opened in 0 runs; `pitfalls.md` in effectively 0 although the worker prompt names it; GemRB `doc/en` or `gemrb-reference.md` in 11 (4%); GemRB C++ source in 112 (50%, 1,381 calls); dsport's own concepts in 200 (89%), because task files link to them. Agents read what is put in front of them and do not go looking. workers.py prompt rule 7: "a killed session loses its work, so spend on the task, not on reading". AGENTS.md: "Keep token use down". Against that, "grep pitfalls.md before debugging" in the same prompt was followed in effectively no run.

## Approach
- Rule 7: keep the size advice (part of a file, never twice, tail of logs) and replace "not on reading" with wording that separates the two cases: looking up how something works (`tools/kb.py`, the READ FIRST pages, one concept section) is part of the task and cheaper than rediscovering it from source; what to avoid is reading whole large files and raw logs.
- Move the pitfalls instruction from prose to a step with a command: "on the first failing run: `tools/kb.py --src pitfalls <scenario or error words>`".
- Add one closing line to the summary format: `consulted: <doc paths or none>`, logged in summary.log, so doc use is visible per run without parsing logs ([task-verifier](/tasks/task-verifier.md) can read it).
- Re-run the doc-usage count over the next 50 worker runs (script: the measurement in this task's context, save it as `tools/doc_usage.py`) and record before/after here.

## Done when
The prompt and AGENTS.md carry the new wording, `consulted:` appears in summary.log, and the before/after table for 50 runs is in this task (target: pitfalls or kb.py used in most runs that hit a failing scenario; GemRB bundle or `doc/en` opened in most runs that read GemRB source).
