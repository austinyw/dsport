---
type: task
title: 'Side effects of travel-region handlers'
description: 'Move handlers that exits.py made into travel regions are skipped, so their text/flags/conditions are lost.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/exits.py, tools/translate/bafbuild.py]
tags: [translator, exits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Side effects of travel-region handlers

## Goal
Keep the travel region and also run the handler's other effects (or gate the travel on its conditions).

## Done when
Those handlers appear as scripts; a scenario crosses one exit and sees the side effect.

## Depends on
- Nothing: this task can start now.
