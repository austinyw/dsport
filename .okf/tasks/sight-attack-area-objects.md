---
type: task
title: 'Sight and attack triggers on area objects'
description: 'INLOS/NOTINLOS/ATTACK handlers registered on objects that are not actors have no GemRB event yet.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios/area_object_sight.json, tests/scenarios/usewith_infopoint.json, .okf/translation/object-triggers.md, .okf/translation/translator-internals.md]
tags: [translator, triggers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Sight and attack triggers on area objects

## Goal
Give such objects a host: an invisible actor, or a proximity region for sight (range in cells × 3 × 16 px).

Result (2026-11-29): Placed non-actor objects with INLOS/NOTINLOS/ATTACK triggers now get invisible sensor host actors (`bafbuild.object_points`, `write_sensor_cre`, `host='sensor'`, `IE_VISUALRANGE=100`, `DNJ_UNHINDERED`, `STATE_INVISIBLE` for sight-only hosts; 11 DS1 sensor scripts generated, unplaced objects stay TODO). Recorded in [Object triggers](/translation/object-triggers.md); `dlint` 0 issues, 0 `TOO BIG`/recursion; updated `usewith_infopoint` (`GF521=1` to suppress well 1250's now-active auto-prompt) and added `area_object_sight` (10/10); 59/59 scenarios pass.

## Done when
Those TODOs are gone; a scenario walks into sight of one.

## Depends on
- Nothing: this task can start now.
