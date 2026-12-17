---
type: task
title: Recognize Actor/COMBAT attack headers on master
description: Recognize Actor/COMBAT attack headers on master.
status: draft
task_state: proposed
parent: master-dialog-start
priority: 5
size: M
depends_on: [/tasks/master-dialog-start.md]
touches: [tools/harness.py, tests/scenarios/bout_pacing.json, tests/scenarios/hostile_turn.json]
tags: [gemrb, compatibility, harness]
---
# Recognize Actor/COMBAT attack headers on master

## Goal
Support Actor/DEBUG and Actor/COMBAT headers after f728a909a. Check damage attribution and attack boundaries. Done when hostile_turn and bout_pacing pass with named combatants on master and ship without relaxing any assertion.

See [six-case reproduction](/reference/gemrb-reference.md#master-dialog-recheck).
