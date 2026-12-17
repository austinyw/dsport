---
type: task
title: 'Retry transient verifier failures without rerunning implementation.'
description: 'Retry transient verifier failures without rerunning implementation.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [tools/workers.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Retry transient verifier failures without rerunning implementation.

**Result** (2026-12-17) `workers.py` runs only the verifier again when it ends without a verdict (a crash, a malformed or
incomplete report, the 5-hour limit): up to 3 runs with the usual backoff, a limit waiting for its reset without using a
try. If none gives a verdict, or the workers are stopped or killed, a marker file makes the next resume of the task start
with the verifier instead of a worker session, as long as the claim, commit and tracked files are unchanged. A verifier
that hit its own turn, dollar or time cap, or changed the branch, is not retried. See "Verifier retry" in
[task-workflow](../project/task-workflow.md).

Checks: `workers.py --selftest` passes. Its new `selftest_retry` drives `run_session` in a throwaway repo and claims file
with a fake agent and counts sessions: crash, malformed, pass = 1 worker and 3 verifiers, merged; limit, crash, pass =
merged with the limit not counted; 3 crashes then a resume = 0 workers and 1 verifier, merged; also the turn cap, a
verifier that edits a tracked file, the stop file, a changed commit and a claim taken over. Not run live: a real Claude,
Codex or Gemini verifier failing, and a real limit reset.
