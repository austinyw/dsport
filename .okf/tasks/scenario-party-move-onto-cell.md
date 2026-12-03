---
type: task
title: 'Scenarios that walk the whole party onto a trigger cell: walk Player1 alone'
description: 'trap_request failed under load because move sent all four members to one 48x48 trigger cell and Player1 was crowded out, so Entered(Player1) never fired. Check move_trigger, place_effect and yes_no_exit for the same pattern.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tests/scenarios/move_trigger.json, tests/scenarios/place_effect.json, tests/scenarios/yes_no_exit.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T07:30:00Z
---

# Scenarios that walk the whole party onto a trigger cell: walk Player1 alone

## Goal
No scenario should rely on Player1 winning the race for one trigger cell when every party member walks to the same point.

Result (2026-12-03): all three region scripts (D1RG0202, D1RG0300, D1RG2601) test `Entered(Player1)`; each scenario now walks Player1 alone with `do` MoveToPoint (until timeouts raised to 10 s) and passes 4/4 under `--all -j4`. The other `move` scenarios (area_object_sight, arena_opening, cell_door, door_blocks, exit_side_effects, party_member_vanishes) test sight, blocking or exits, not a single member's entry.

## Context
[Scenario format](/testing/scenario-format.md) ("Walking one member onto a trigger cell"), [trap-request-flaky](/tasks/trap-request-flaky.md). DSHarness's `move` runs `MoveToPoint` on every member. A DS move-trigger region is one 48x48 px cell, and its script often tests `Entered(Player1)` (D1RG2A00 does). Under `-j4` load another member can take the spot, so Player1 stops outside the cell. `trap_request` failed 2 of 4 parallel runs this way and now walks Player1 alone with `{"do": "MoveToPoint([x.y])"}`.

Seen 2026-12-03 in trap-request-flaky's three `--all -j4` runs (other workers busy): `place_effect` failed twice (`UNTIL timeout: Global("TL32","GLOBAL",1)`, "the handler ran the flash block") and `move_trigger` once ("stepping on the bridge cell ran the handler", "trap re-arms: entering again runs the handler again"). Both walk the whole party onto a trigger cell.

## Approach
For each scenario in `touches`, read the target region's script (`work/ds1/merged/baf/<area><nn>.baf`). If it tests `Entered(Player1)` or another single member, replace the `move` with a `do` MoveToPoint for that member and poll the result with an `until`. Run each scenario 4x with `harness.py --all -j4 --retry 0 <name> <name> <name> <name>`.

## Done when
Each scenario that has the pattern walks only the member its trigger checks, and passes 4/4 in parallel.
