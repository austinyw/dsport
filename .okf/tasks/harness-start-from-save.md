---
type: task
title: 'Harness: start from a save'
description: 'Scenarios can only start from a new game.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py, gemrb/GUIScripts/darksun/Start.py, tests/scenarios/start_from_save.json, tests/scenarios/save_fixture.json, .okf/testing/scenario-format.md]
tags: [harness, saves]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Harness: start from a save

## Goal
`start.save` loads a saved game.

Result (2026-12-02): `start.save` names a save (a folder path, or a name looked up in `build/harness/saves/`, the build's saves, main's saves); `tools/harness.py` copies it into the run's saves and `Start.py` loads it (`DSHarness.ScenarioSave`) instead of a new game. `start.save_by` names a scenario that makes the save, run first each time. Scenario `start_from_save` (with `save_fixture`) passes; a missing save fails before GemRB starts. Details: [Scenario format](/testing/scenario-format.md), "Starting from a save".

## Done when
A scenario starts from a save.

## Depends on
- Nothing: this task can start now.
