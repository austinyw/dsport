---
type: task
title: 'Review conditions assumed true'
description: 'Over 32 paths, area-script conditions are assumed true (43 cases); check each.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [work/ds1/src/todo (read only)]
tags: [translator, verification]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Review conditions assumed true

## Goal
Each of the 43 cases is either fine or gets a fix/task.

Result (2026-11-28): nothing to fix. Since 063e0df the branch budget cuts to a resume point instead of assuming the condition true; no such case is left (567 budget resume points in DS1).

## Done when
Findings recorded in [Translator internals](/translation/translator-internals.md).

## Depends on
- Nothing: this task can start now.
