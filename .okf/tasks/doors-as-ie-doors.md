---
type: task
title: 'Doors as IE doors'
description: 'Doors are baked into the background, so the arena gates block exits; make them IE doors and translate SET_DOOR/UNBLOCK_CELL.'
status: draft
task_state: open
priority: 1
size: L
depends_on: []
touches: [tools/rgn2area.py, tools/ie/formats.py, tools/translate/actions.py]
tags: [areas, doors]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Doors as IE doors

## Goal
Doors open/close with WED door polygons and search-map changes; scripts unlock them.

## Done when
A scenario opens the arena gate by script and walks through.

## Depends on
- Nothing: this task can start now.
