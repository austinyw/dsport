---
type: task
title: 'Harness: combat outcomes'
description: 'Scenarios cannot report combat results (deaths, HP, who attacked whom).'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/hostile_turn.json, .okf/testing/scenario-format.md]
tags: [harness, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Harness: combat outcomes

## Goal
Result (2026-11-29): done. `DSHarness.py` now polls party HP/deaths (and optional `watch_actors` deaths) via `TrackCombat()` and records `{"combat": {...}}` expect steps; `tools/harness.py` parses GemRB's native `[Actor/DEBUG]: Performattack`, `[Attack/COMBAT]`, and `[Actor/COMBAT]` lines from `run.log`, prints `hp`, `death`, and `combat` attack lines in the report, and evaluates `combat` expects (`attacker`, `target`, `result`, `min_damage`, `max_damage`, `min_count`, `max_count`, `death`). `hostile_turn` checks the Guard -> Jora hit outcome and passes (10/10 expects).

Combat events in the report and an expect on them.

## Done when
hostile_turn checks an attack outcome.

## Depends on
- Nothing: this task can start now.
