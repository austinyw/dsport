---
type: task
title: 'Plan: slim the suite gate (quarantine flakers, targeted gate, gate refusals, library runner)'
description: 'The user asked for a review of the workflow (2026-12-06): the task queue and the verifier stay, the full-suite merge gate and its flakes go. Files the four changes the user picked as tasks.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [.okf/tasks/]
tags: [workflow, process]
verify_none: 'task files only: no build input, scenario or run tool'
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-07T02:50:00Z
---

# Plan: slim the suite gate

## Goal
File the workflow changes the user picked (user, 2026-12-06: "file 1-3 and 5") after a review of the logs.

Result: filed [suite-flaky-quarantine](/tasks/suite-flaky-quarantine.md), [suite-gate-targeted](/tasks/suite-gate-targeted.md), [verifier-gate-refusal-retry](/tasks/verifier-gate-refusal-retry.md) and [library-runner-logic-suite](/tasks/library-runner-logic-suite.md); promoted [gemrb-library-runner-combat-port](/tasks/gemrb-library-runner-combat-port.md) to `open`, P2.

## What the logs showed (2026-12-04 to 2026-12-06)
- Suite time (`build/baseline-history-*.jsonl`): DS1 152 scenarios in 678-1143 s at `-j4`; DS2 25 scenarios in 336-664 s plus reruns of up to 1011 s. A game-touching task runs both for its receipt, main's baseline runs both again after the merge, and a branch behind main is told to merge, rebuild and rerun.
- Flakes (`work/flaky.log`): 196 entries over 82 merges, 46 distinct scenarios (84 on 12-04, 21 on 12-05, 91 on 12-06). Most often: `ds2_death_give` 20, `pickup_pile` 12, `ds2_allegiance` 12, `ds2_intr_speech` 11, `ds2_journal_end` 9. `pitfalls.md` gives the same cause each time: fails in a full run under load, passes alone.
- Verifier (`work/worker-logs/summary.log`): of 69 `VERIFY-FAIL` / `VERIFY-NEEDS-USER` lines, 53 say "the verifier passed it, but session.py finish refused"; 15 went to `needs-user`. Since 12-05 the verifier cost $62 and 9.7 min a run, the workers $393 and 43 min a run.
- `work/force.log`: 7 user `--force` entries, all for the known DS2 D2RG44 load timeouts.
- 34 task files are about flakes, timeouts or baseline regressions.

## Not filed (the user did not pick them)
- One `harness.py --all` at a time machine-wide.
- A freeze on workflow self-tuning tasks.
