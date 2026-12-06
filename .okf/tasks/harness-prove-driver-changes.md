---
type: task
title: 'harness --prove: prove a scenario that tests a change to the test driver'
description: '--prove syncs the branch''s DSHarness.py and harness.py into the run on main''s game, so a scenario testing a driver fix passes on both sides and must claim covers_existing.'
status: draft
task_state: proposed
priority: 4
size: S
parent: harness-dt-trace-stale-value
depends_on: []
touches: [tools/harness.py, tools/receipt.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T05:20:00-05:00
---

# harness --prove for test-driver changes

**Opened (agent, 2026-12-06):** from [harness-dt-trace-stale-value](/tasks/harness-dt-trace-stale-value.md).

## Context
- `dialog_trace_stale` tests a fix in `DSHarness.Choose`. `harness.py --prove` runs main's game with this checkout's `DSHarness.py` and `harness.py` (scenario-format.md, "Proving a new scenario"), so the base run passes too, and the scenario had to say `covers_existing` with a note on the by-hand proof (reverting the reset line made it FAIL).

## Approach
Let `--prove` take main's `DSHarness.py` (and main's `harness.py` report code, or a `git show main:` copy) for the base run when the branch changes them, or add a `"proves_driver"` key that runs the base with the branch's driver change reverted. Then drop `covers_existing` from `dialog_trace_stale`.

## Done when
`--prove dialog_trace_stale` records base FAIL / head PASS without a hand-made revert.
