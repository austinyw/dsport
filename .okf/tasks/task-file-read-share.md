---
type: task
title: 'Cut whole reads of task files'
description: 'Since 2026-12-06 reading .okf/tasks/*.md is 8.7 M tokens carried (6.8% of worker output, 270 calls), the largest doc-read item left after kb.py --section.'
status: draft
task_state: proposed
priority: 6
size: S
parent: kb-section-usage-check
touches: [tools/session.py, tools/kb.py]
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Cut whole reads of task files

**Opened (agent, 2026-12-10):** from [kb-section-usage-check](/tasks/kb-section-usage-check.md).

## Why
After the kb-section-reader merge, READ FIRST pages are opened through `kb.py --section` (81 of 88 runs), but `.okf/tasks/*.md` reads carry 8.74 M of the 15.7 M non-section `.md` tokens. Long task files (result logs, verifier sections) are read whole, often more than once, and other tasks' files too (parents, siblings).

## Do
- Split the 270 calls: own task file vs other task files, first read vs re-read, whole vs ranged (extend `tools/token_report.py` or `tools/doc_usage.py`).
- Pick the cheapest fix for the biggest part, for example `session.py start` printing the task's Do / Done when / Verifier sections, or `kb.py --section` naming task-file headings in the worker prompt.

## Done when
The split is in the result and one change is merged that targets the largest part, with a later check filed.
