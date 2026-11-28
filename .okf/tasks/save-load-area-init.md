---
type: task
title: 'Area init after loading a save'
description: 'Loading a save inside an area does not re-run the init (DS_AREA is saved); check what DS did.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translator, saves]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Area init after loading a save

## Goal
Area-init semantics match DS on load.

## Done when
Behaviour documented, and fixed if DS re-ran init on load.

## Depends on
- Nothing: this task can start now.
