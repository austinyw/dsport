---
type: task
title: 'Use structured worker result output and validate it before routing outcomes.'
description: 'Use structured worker result output and validate it before routing outcomes.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [tools/workers.py, tools/worker_result.py, tools/doc_usage.py, tools/workers_api.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Use structured worker result output and validate it before routing outcomes.

**Result** (2026-12-17) Worker and verifier sessions now report a JSON object held to a schema (`tools/worker_result.py`;
`claude --json-schema`, `codex exec --output-schema`), and `workers.py` checks it again before it verifies, merges or
backs off. A malformed report is `INVALID-RESULT` (verifier: `VERIFY-ERROR`) and a missing one `NO-SUMMARY`: both are
failed runs and the task stays claimed. Gemini and old logs are still read from their `key: value` lines, with the same
slug and outcome checks. `doc_usage.py` reads the new reports; `workers_api.py`'s launch wrapper takes the `backend`
argument `run_session` already passed (it raised a TypeError).

Checks: `worker_result.py --selftest` and `workers.py --selftest` pass (the latter replays sound, malformed and missing
reports through `run_session`: only a sound `done` reaches the verifier). All existing worker logs read again: the 825
`DONE` and 127 `NEEDS-USER` logs keep their outcome, and no `VERIFIED` or `VERIFY-FAIL` log loses its verdict. Live
through `workers.launch` with a smoke prompt: Claude worker (two background waits, then the report), Claude verifier,
Codex verifier. Not run live: a full task, a Codex worker session, and `workers_api.py`.
