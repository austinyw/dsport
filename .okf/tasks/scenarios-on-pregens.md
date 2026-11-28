---
type: task
title: 'Scenarios on a pregen party'
description: 'Harness scenarios still start with the demo protagonist (Player1 alone, human, class 155); move the default to a DS pregen so dialogs that test Race/Class see a real DS PC.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/ds1-party-chargen.md]
touches: [gemrb/GUIScripts/darksun/DSHarness.py, gemrb/GUIScripts/darksun/SetupGame.py, tests/scenarios/]
tags: [harness, chargen]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T02:00:00Z
---

# Scenarios on a pregen party

## Goal
A new game now starts with a pregen party ([DS1 party creation](/tasks/ds1-party-chargen.md)), but `DSHarness.ScenarioParty` defaults to 0 (the demo's protagon.cre alone) so the 49 older scenarios kept their behaviour. The protagonist's class (155) is no DS class, so translated dialogs that test Race/Class/Gender, and anything that counts party members, are tested against a party the game never makes.

## Approach
- Pick a default (e.g. one pregen alone, or a full party) and run `tools/harness.py --all` with it; triage each failure: a scenario that assumed one PC (moves, follow, combat timing, `Player1` stats it set by hand) or a dialog branch that now changes with race/class.
- `charname_reply` expects the name "Jora the Seeker": switch it to the pregen's name.

## Done when
`--all` passes with the new default, and scenario-format names it.

## Depends on
- [DS1 party creation](/tasks/ds1-party-chargen.md).
