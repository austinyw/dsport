---
type: task
title: 'Doc usage after the lookup wording: measure 50 worker runs'
description: 'Re-run tools/doc_usage.py --last 50 once 50 worker runs have finished after worker-prompt-doc-lookups, and record the after table against the before one.'
status: stable
task_state: done
wait_runs: 50
wait_since: '2026-12-04 01:37:32'
priority: 4
size: S
depends_on: [/tasks/worker-prompt-doc-lookups.md]
touches: [.okf/tasks/worker-prompt-doc-lookups.md, tools/doc_usage.py]
tags: [workflow, docs, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T09:00:00Z
---

# Doc usage after the lookup wording: measure 50 worker runs

**Opened:** follow-up of [worker-prompt-doc-lookups](/tasks/worker-prompt-doc-lookups.md), whose before table covers 231 runs (2026-12-01..04).

## Approach
- Start only when at least 50 finished worker runs postdate the worker-prompt-doc-lookups merge (count the `DONE` lines in `work/worker-logs/summary.log` after it; if fewer, leave the task open and stop).
- `tools/doc_usage.py --last 50` (add `--since` the merge date to be sure no older run is counted); paste the after table next to the before one in worker-prompt-doc-lookups.md.
- Check `consulted:` appears in the summary.log lines of those runs.
- If the targets are missed (pitfalls or kb.py in most runs that hit a failing run; GemRB bundle or doc/en in most runs that read GemRB source), file a task with the next wording or tooling change (e.g. kb.py run by session.py start for the task, or by the harness on a FAIL).

## Progress
- 2026-12-04: claimed by a worker right after the merge (6b4a647, 2026-12-04 01:37:27 -0500); `summary.log` held 0 `DONE` lines after it, so the task was left open per the approach. Count the `DONE` lines dated after 2026-12-04 01:37:32 (the worker-prompt-doc-lookups run itself) before starting again.
- 2026-12-04 (second claim): still 1 `DONE` line after 01:37:32 (docs-hook-nudges, 01:37:53), so too early again. Each early claim costs a worker run (~$0.40), so the task is parked as `later`; [task-run-count-gate](/tasks/task-run-count-gate.md) adds a gate so it can go back to `open` and stay unclaimable until 50 runs have finished.
- 2026-12-04: back to `open` with `wait_runs: 50`, `wait_since: '2026-12-04 01:37:32'`; `okf_tasks.py` keeps it blocked (board shows the run count) until 50 `DONE` lines postdate that time.
- 2026-12-04 (third claim): 51 `DONE` lines postdate 01:37:32, so measured. `doc_usage.py --since` now takes a time as well as a date (`datetime.fromisoformat`). All 50 counted runs started after the merge (earliest log w2-20261204-140744). After table and verdicts are in [worker-prompt-doc-lookups](/tasks/worker-prompt-doc-lookups.md): both targets met (failing run -> pitfalls/kb 14/14; GemRB source -> bundle/doc 11/21, narrowly), `consulted:` in every post-merge session line. No follow-up filed.

## Done when
The after table is in worker-prompt-doc-lookups.md, with a one-line verdict per target.
