---
type: task
title: 'Require proof reports to fail for the intended assertion and reason on baseline.'
description: 'Require proof reports to fail for the intended assertion and reason on baseline.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 1
size: M
depends_on: []
touches: [tools/harness.py, tools/receipt.py]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Require proof reports to fail for the intended assertion and reason on baseline.

# Result

`harness.py --prove` and `session.py finish` accept a FAIL on main only when main's failing lines are exactly the ones the scenario's `base_fails` names, each with a reason. An early end, an unrelated failure or a run without a report is refused. See "The failure on main must be the intended one" in [Scenario format](/testing/scenario-format.md).

Checked by `tools/receipt.py --selftest` (17 report cases for both runners, 2 finish cases) and by live proves: `dialog_trace_stale` was refused without `base_fails` and is proven with it; a throwaway lib scenario was refused for an undeclared `until` timeout.
