---
type: task
title: 'Conditions on object fields'
description: 'Translate conditions on DS object fields (''special'', N).M (hp, status, allegiance, ...).'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/translate/core.py]
tags: [translator, conditions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Conditions on object fields

## Goal
Conditions like `obj.field == v` become IE triggers (HPLT, StateCheck, Allegiance, ...).

## Approach
Inventory the field numbers used (`work/ds1/src/todo`), map each to a trigger; field meanings in `ref/opends/docs/reference/object-formats.md` and yuan-ti dsun-exe-reference.

## Done when
The TODO group shrinks; mapped fields are listed in [Translator internals](/translation/translator-internals.md).

## Depends on
- Nothing: this task can start now.
