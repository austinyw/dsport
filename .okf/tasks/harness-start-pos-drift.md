---
type: task
title: 'Harness: the party is not at start.pos when the steps run'
description: 'usewith_infopoint started the party at (3312, 4330) in D1RG29, but Player1 stood at the pool edge (about 3285, 4040) when the click came.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios]
tags: [harness, scenarios]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Harness: the party is not at start.pos when the steps run

## Goal
A scenario's `start.pos` places the party where it says, or the report says where the party really is.

**Result (2026-12-02):** cause: `LeaveAreaLUA` places with jump=true, so `Actor::SetPosition` runs `Map::AdjustPosition`, which moves the actor from an unwalkable/occupied point to the nearest free one (deterministic per point; (3312, 4330) in D1RG29 becomes (3192, 4422)). The pool-edge spot seen in well-click-dead-zone came later (the party walking), not from the start move. DSHarness now reads Player1's position by `SaveObjectLocation(...,Player1)` before `ready`, the report prints `at=[x, y]` when it differs, and a `start.pos` more than 32 px off fails the run. 12 scenarios (dialog_call_loop, give_items, merchant_store, outcast_menu, race_halfling, race_halfling_insult, stat_roll_halfling, store_window, talk_range_guard, trap_request, usewith_infopoint, widescreen) started on moved points; their `pos` now holds the point the engine used (behaviour unchanged), and all pass. Details: [Scenario format](/testing/scenario-format.md).

## Context
- Found in [well-click-dead-zone](/tasks/well-click-dead-zone.md). The report printed `ready d1rg29 pos=[3312, 4330]`, yet the screenshots after the click show Player1 (green circle, tooltip "Jora the ...") at the pool's lower edge, about (3285, 4040), ~290 px north. Her standing there swallowed the scenario's click on the well's box centre.
- (3312, 4330) is probably south of the brick wall at the map's bottom edge (outside the walkable part). Check whether GemRB moved her to a free spot, whether the area init moved her, or something else.
- This GemRB has no `NearLocation` trigger (`Invalid scripting trigger`), so a scenario cannot check a position by script.

## Done when
The cause is known, and `ready` reports the actual position (or a `start.pos` on an unwalkable point fails the run with a clear message).
