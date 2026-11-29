---
type: task
title: 'Wall occlusion polygons'
description: 'Actors walk over baked-in walls; add WED wall polygons from the GMAP wall data.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/rgn2area.py, tools/ie/formats.py, tools/plain/areasrc.py, tests/scenarios/wall_occlusion.json]
tags: [areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Wall occlusion polygons

## Goal
Actors are hidden behind walls as in IE games.

Done (2026-11-29): extracted DS1 GMAP wall polygons per tile row (`rgn2area.wall_polygons`, 5,162 polygons / 58,770 vertices across 32 WEDs) with `WF_HOVER` baselines (`plain/areasrc.py`, `ie/formats.write_wed`); verified behind/in-front screenshots in `wall_occlusion` and 60/60 scenarios passing.

## Done when
A screenshot shows an actor occluded by a wall.

## Depends on
- Nothing: this task can start now.
