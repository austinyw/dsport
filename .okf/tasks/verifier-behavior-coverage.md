---
type: task
title: 'Require verifier to assess whether scenarios exercise player-visible behavior.'
description: 'Require verifier to assess whether scenarios exercise player-visible behavior.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 3
size: M
depends_on: []
touches: [tools/workers.py, tools/worker_result.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Require verifier to assess whether scenarios exercise player-visible behavior.

## Result

Done 2026-12-17. The verifier has a sixth required check, `check-behavior`: it states what a player notices of the
change and names the expectation that observes it. It fails when only internal state is checked although the visible
result could be, or when `verify_none:` covers a change players notice. `n/a` needs a reason. A pass without the check
is no verdict, and a failed check sends the task back, like the other checks (`workers.require_checks`). The worker
prompt tells authors to name that expectation. Documented in `.okf/project/task-workflow.md`, "Unattended workers".

Players notice nothing: only worker tooling and docs change. Checked by `tools/workers.py --selftest` (a missing and a
failed `check-behavior`, and every check explained in the prompts) and `tools/worker_result.py --selftest`. Not tried:
a live verifier session with the new prompt.
