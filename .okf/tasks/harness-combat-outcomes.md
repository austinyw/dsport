---
type: task
title: 'Harness: combat outcomes'
description: 'Scenarios cannot report combat results (deaths, HP, who attacked whom).'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Harness: combat outcomes

## Goal
Combat events in the report and an expect on them.

## Done when
hostile_turn checks an attack outcome.

## Depends on
- Nothing: this task can start now.
