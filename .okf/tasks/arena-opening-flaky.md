---
type: task
title: 'Scenario arena_opening is flaky under parallel runs'
description: 'arena_opening failed once in harness --all -j4 at "both copies of 269 died" (21/22 expects) and passed on the rerun; likely a timing or combat-roll race.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/arena_opening.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
sources:
  - id: arena-opening
    resource: /gameplay/arena-opening.md
    title: 'Arena opening'
---

# Scenario arena_opening is flaky under parallel runs

## Goal
In task init-arm-sets-flaky (2026-12-02), run 2 of `harness.py --all` failed `arena_opening` with 21/22 expects: "both copies of 269 died (a name-based Kill would hit the first one's corpse again)". It passed on the automatic rerun. See [Arena opening](/gameplay/arena-opening.md).

## Approach
Reproduce under load (`--all`, or several `harness.py arena_opening` runs at once) and look at the failing run's run.log: did the second 269 not die in time (then poll with an `until` before the expect instead of a fixed wait), or did the kill go to the wrong copy (a real bug)?

## Done when
`arena_opening` passes in three `harness.py --all` runs in a row without reruns.
