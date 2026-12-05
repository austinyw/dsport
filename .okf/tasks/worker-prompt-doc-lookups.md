---
type: task
title: 'Worker prompt and AGENTS.md: doc lookups are not the reading to avoid'
description: 'The prompt says spend on the task not on reading and AGENTS.md says keep token use down; exempt targeted doc lookups so the cost rules stop arguing against the docs.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/kb-lookup-tool.md]
touches: [tools/workers.py, tools/doc_usage.py, AGENTS.md, .okf/project/working-rules.md, .okf/project/task-workflow.md]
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

## Done (2026-12-04)
- `tools/workers.py` rule 7: "spend on the task, not on reading" is gone; lookups (`tools/kb.py`, then the one concept section or READ FIRST page) are named part of the task, bulk (whole files, rereads, raw logs) is what to avoid. Rule 2: on the first failing build, test or scenario run, `tools/kb.py --src pitfalls <scenario or error words>`.
- Closing summary is now five lines; `consulted: <doc paths and kb.py queries, or none>` is in `SUMMARY`, so it lands in `summary.log` with the others.
- AGENTS.md intro and the "Keep token use down" must (now "Look things up; keep bulk down"), working-rules.md token economy and task-workflow.md carry the same split.
- `tools/doc_usage.py` is the measurement: per-source run counts plus the two targets (`--last 50` for the after count, `--runs` per run).

### Before (all 231 finished worker runs, 2026-12-01..04, `tools/doc_usage.py`)
| source | runs |
|---|---|
| GemRB bundle | 3 (1%) |
| GemRB doc/en, gemrb-reference/facts | 13 (5%) |
| GemRB source | 116 (50%) |
| pitfalls.md or kb.py --src pitfalls | 4 (1%) |
| kb.py (any) | 3 (1%) |
| dsport .okf concepts (not tasks) | 227 (98%) |
| `consulted:` line | 0 |
| failing run -> pitfalls or kb | 0/95 (0%) |
| GemRB source -> bundle or doc/en | 14/116 (12%); doc opened before source in 5/116 (4%) |

The failing-run detector (FAIL / N failed / Traceback in a harness, build or test result) is broad, so 95 is an upper bound. The after table needs 50 new worker runs: [doc-usage-after](/tasks/doc-usage-after.md).

### After (the last 50 finished worker runs started after the merge, all 2026-12-04, `tools/doc_usage.py --since "2026-12-04 01:37:32" --last 50`; [doc-usage-after](/tasks/doc-usage-after.md))
| source | before (231 runs) | after (50 runs) |
|---|---|---|
| GemRB bundle | 3 (1%) | 2 (4%) |
| GemRB doc/en, gemrb-reference/facts | 13 (5%) | 13 (26%) |
| GemRB source | 116 (50%) | 21 (42%) |
| pitfalls.md or kb.py --src pitfalls | 4 (1%) | 28 (56%) |
| kb.py (any) | 3 (1%) | 37 (74%) |
| dsport .okf concepts (not tasks) | 227 (98%) | 43 (86%) |
| `consulted:` line | 0 | 50 (100%) |
| failing run -> pitfalls or kb | 0/95 (0%) | 14/14 (100%) |
| GemRB source -> bundle or doc/en | 14/116 (12%) | 11/21 (52%) |
| doc opened before source | 5/116 (4%) | 1/21 (4%) |

Verdict per target:
- **Pitfalls or kb.py in most runs that hit a failing run: met** (14/14, up from 0/95).
- **GemRB bundle or doc/en in most runs that read GemRB source: met, narrowly** (11/21, up from 12%). The docs are still opened after the source in 20 of 21 runs: the guard hook's gemrb-facts note fires on the first source read, so the lookup comes second. Not a target, so no follow-up filed.
- **`consulted:` in summary.log: met.** Every DONE / NEEDS-USER / FAILED session line from a session started after the merge has it; the 21 lines after 01:37:32 without it are sessions already running at the merge (until 02:01) and verifier `VERIFIED` lines, which have no closing summary.
