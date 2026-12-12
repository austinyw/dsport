---
type: task
title: 'Cut whole reads of task files'
description: 'Since 2026-12-06 reading .okf/tasks/*.md is 8.7 M tokens carried (6.8% of worker output, 270 calls), the largest doc-read item left after kb.py --section.'
status: draft
task_state: done
priority: 6
size: S
parent: kb-section-usage-check
touches: [tools/session.py, tools/kb.py, tools/token_report.py, tools/workers.py, .okf/project/task-workflow.md]
verify_none: dev tools and docs only (session start output, token report, worker prompt); no game build input, scenario or GemRB-run tool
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

**Result (agent, 2026-12-11):** The largest part is the worker's own first whole read of its task file; `session.py start` now prints the task's actionable sections so that read is not needed.
- Split (`tools/token_report.py --task-files --since 2026-12-06`, new flag; 717 sessions, 1124 reads of `.okf/tasks/*.md` by Read or a shell Get-Content/cat/sed/Select-String, 41.6 M carried; more than the 8.74 M before because shell reads count their whole result): own / first / whole 22.04 M (52.9%, 283 calls); other / first / ranged 8.75 M (21.0%, 339); own / first / ranged 7.54 M (18.1%, 82); own / re-read / ranged 1.09 M (203); other / first / whole 1.08 M (66); other / re-read / ranged 0.72 M; own / re-read / whole 0.35 M; other / re-read / whole 0.04 M. Re-reads are small (5.7%); the cost is the first read carried through the session.
- Change: `kb.task_brief` (printed by `session.py start` as a `TASK` block after READ FIRST) drops frontmatter and title and cuts Context / Result / Findings / Progress / Outcome / Notes / Status / Done sections, inline `**Result ...**` logs and anything past 6000 characters to a one-line `kb.py --section` pointer; Verifier sections stay whole. Over the 179 open / in-progress / proposed / needs-user task files the brief averages 332 tokens against 993 for the whole file (-67%). The worker prompt (`workers.py`) tells workers not to read the task file whole; `task-workflow.md` documents the block. Checks: `kb.py --selftest` new "task brief" case passes (its one failure is the existing kb-selftest-ui-journal-fail); `session.py --selftest` passes.
- Later check filed: [task-file-read-check](/tasks/task-file-read-check.md).
