---
type: task
title: 'Scenario trap_request fails "the trap went off on Player1" under load'
description: 'trap_request failed twice in a row (parallel and rerun) with expects 4/5, "skill 0: the trap went off on Player1", in talk-click-serf-flaky''s harness --all -j4 while 5 unattended workers loaded the machine.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/trap_request.json, .okf/testing/scenario-format.md]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T06:45:00Z
---

# Scenario trap_request fails "the trap went off on Player1" under load

## Goal
In talk-click-serf-flaky (2026-12-03), `harness.py --all -j4` failed `trap_request` both in parallel and on its one rerun: expects 4/5, `FAIL skill 0: the trap went off on Player1`. The scenario has no `click` step, and that branch changed only DSHarness's click aim, so the failure predates it (or depends on load: 5 workers were building and testing at the same time).

**Result (2026-12-03):** Reproduced (2/4 parallel runs failed); in the failing runs the damage SPL never loaded. The cause was the scenario's party-wide `move`: all four members walked to one point inside the 48x48 Move0 cell, and when another member got there first, Player1 was left outside, so the region's `Entered(Player1)` never created the trap helper. The scenario now walks only Player1 (`do` MoveToPoint) and polls for the HP loss for up to 10 s. Result: 4/4 in parallel, and `trap_request` passed in three full `harness.py --all -j4 --retry 0` runs in a row (119/121, 119/121, 121/121; the other failures are filed below). The same pattern in other scenarios is filed as [scenario-party-move-onto-cell](/tasks/scenario-party-move-onto-cell.md) (place_effect and move_trigger failed in those runs), and a follow_clone flake as [follow-clone-flaky](/tasks/follow-clone-flaky.md).

## Context
[Trap requests](/tasks/trap-requests.md), [harness-start-pos-drift](/tasks/harness-start-pos-drift.md) (start positions moved by `AdjustPosition`), [Scenario format](/testing/scenario-format.md).

## Approach
Run `harness.py --all -j4 trap_request trap_request trap_request trap_request` on an idle and a loaded machine; read the failing run's `events.jsonl`: did the skill-0 case trigger the trap on time, or did a timing wait run out?

## Done when
`trap_request` passes in three `harness.py --all` runs in a row without reruns.
