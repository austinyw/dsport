---
type: task
title: 'Scenario trap_request fails "the trap went off on Player1" under load'
description: 'trap_request failed twice in a row (parallel and rerun) with expects 4/5, "skill 0: the trap went off on Player1", in talk-click-serf-flaky''s harness --all -j4 while 5 unattended workers loaded the machine.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/trap_request.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T06:45:00Z
---

# Scenario trap_request fails "the trap went off on Player1" under load

## Goal
In talk-click-serf-flaky (2026-12-03), `harness.py --all -j4` failed `trap_request` both in parallel and on its one rerun: expects 4/5, `FAIL skill 0: the trap went off on Player1`. The scenario has no `click` step, and that branch changed only DSHarness's click aim, so the failure predates it (or depends on load: 5 workers were building and testing at the same time).

## Context
[Trap requests](/tasks/trap-requests.md), [harness-start-pos-drift](/tasks/harness-start-pos-drift.md) (start positions moved by `AdjustPosition`), [Scenario format](/testing/scenario-format.md).
- Seen again 2026-12-03 in spell-area-cone-flaky's `--all -j4` runs: failed in 1 of 4 runs, and its rerun alone failed too (`UNTIL timeout: HPPercentLT(Player1,100)`, `expect FAIL skill 0: the trap went off on Player1`). Failing on the rerun as well suggests a random cause (e.g. a damage or save roll), not load alone.

## Approach
Run `harness.py --all -j4 trap_request trap_request trap_request trap_request` on an idle and a loaded machine; read the failing run's `events.jsonl`: did the skill-0 case trigger the trap on time, or did a timing wait run out?

## Done when
`trap_request` passes in three `harness.py --all` runs in a row without reruns.
