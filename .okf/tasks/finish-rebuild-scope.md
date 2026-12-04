---
type: task
title: 'session.py finish queues a main rebuild only for build or scenario changes'
description: 'A merge that changes only workflow tooling, docs or tasks no longer starts mainbuild.py; build inputs queue a build, tests/ and the harness queue a baseline.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/session.py, tools/mainbuild.py, .okf/project/task-workflow.md]
tags: [workflow, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:10:00Z
---

# session.py finish queues a main rebuild only for build or scenario changes

**Opened (user request, 2026-12-04):** "finish shouldn't call mainbuild.request if all it's changing is Claude tooling. There's a difference between build scripts and harness scripts."

**Result (2026-12-04):** `mainbuild.request_reason(files)` -> build / baseline / None; `finish` diffs main across its merge and skips `request()` on None, printing `main rebuild not needed`. `mainbuild.py --selftest` ok. Over the 40 merges into main on 2026-12-04: 30 would have started nothing, 7 a build, 3 a baseline only.

## Context
`session.py finish` called `mainbuild.request()` after every merge. The rebuilder then found nothing stale for a docs- or tooling-only merge, but meanwhile `.rebuild.json` said `queued`, `session.py start` printed `BASELINE ... being made`, and a `serve` process was started. While a quiet-machine job runs (harness-instance-cap's calibration) a merge should not start anything.

## Approach
- `mainbuild.request_reason(files)`: what the merged files ask of the rebuilder. A build input (`buildstamp._is_input` over `tools/`, `gemrb/`, `patches/`) asks for a build (and then a baseline); `tests/` or `tools/harness.py` (what `baseline_key` covers) ask for a baseline only; anything else (`.okf/`, `session.py`, `kb.py`, `workers.py`, hooks, other dev tools) asks for nothing.
- `finish` diffs main before and after its merge and calls `request()` only when there is a reason; else it prints that no rebuild is needed. An already-merged branch (no diff known) still requests. `session.py rebuild` stays unconditional.

## Done when
- A self-test shows the classification: docs/workflow tools -> none, `tools/harness.py` / `tests/` -> baseline, `tools/translate/...` / `gemrb/...` -> build.
