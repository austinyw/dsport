---
type: task
title: 'Scenarios whose expect reads back a value the scenario set'
description: 'A scan found 24 scenarios with an expect on a global the scenario itself set to that value; check each and make it test the translated behaviour.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tests/scenarios]
tags: [testing, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# Scenarios whose expect reads back a value the scenario set

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
Confirmed by reading: `ds2_request_codes` runs raw `do` actions and then expects `Global("DSTREQ","GLOBAL",1)` right after its own `SetGlobal` (its fix is [ds2-request-codes-real-scenario](/tasks/ds2-request-codes-real-scenario.md)). Candidates from the same scan (count of such expects), unchecked: area_init 1, cinematic_screen 1, ds2_fight_over 1, ds2_intr_speech 1, ds2_intro 1, exit_side_effects 2, follow_clone 3, move_trigger 1, pickup_given 1, pickup_pile 1, place_effect 1, set_door 1, skill_dialog_pickpocket 2, skill_dialog_trap 2, skill_lockpick 1, stat_roll_dagger 1, stat_roll_lie 1, talker_look 2, toggle_scenery 1, use_toggle 1, usewith_creature 1, usewith_object 1, zombie_follow 1. Some will be fine (a precondition check, or a value a script must leave alone): say so per scenario.

## Approach
- Per scenario: is the expect a precondition, a "must not change" check, or the only proof? For the last kind, replace it with a check of what the translated script or dialog does (a different variable, an actor state, a journal entry, a log line).
- Also list scenarios where a raw `do` performs the action the translated handler should perform. Split into further tasks if more than about 8 need real rework.

## Done when
Every listed scenario has a one-line verdict in this task, the weak ones are fixed and pass, and each fixed one fails when its handler is removed from the built script (try one by hand per fix and note it).
