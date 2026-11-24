---
type: task
title: 'Monsters as full CREs'
description: 'CREs are patched from the demo rabbit; carry DS stats, attacks, saves, level and allegiance properly.'
status: draft
task_state: open
priority: 2
size: L
depends_on: []
touches: [tools/actors.py, tools/ie/formats.py]
tags: [cre, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Monsters as full CREs

## Goal
Creature records reflect DS character/combat records (natural attacks, AC, THAC0, HP, saves).

## Context
Character record layout: `tools/vendor/ds1_parsers.py` (CHARACTER_RECORD_SIZE) and opends object-formats.md.

## Done when
A combat scenario shows DS-like damage numbers.

## Depends on
- Nothing: this task can start now.
