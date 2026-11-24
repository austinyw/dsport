---
type: task
title: 'Sight and attack triggers on area objects'
description: 'INLOS/NOTINLOS/ATTACK handlers registered on objects that are not actors have no GemRB event yet.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/translate/bafbuild.py]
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

## Done when
Those TODOs are gone; a scenario walks into sight of one.

## Depends on
- Nothing: this task can start now.
