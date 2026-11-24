---
type: task
title: 'Adjacency tests for clicks'
description: 'DS handlers test NEXTTO(gname[5], obj); today a click works from any distance.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/core.py]
tags: [translator, interaction]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Adjacency tests for clicks

## Goal
Clicks on far objects make the PC walk there first (or the handler checks Range), as DS required.

## Done when
A scenario clicks a far object and the effect waits until the PC is adjacent.

## Depends on
- Nothing: this task can start now.
