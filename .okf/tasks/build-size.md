---
type: task
title: 'Build size'
description: 'The build is 1.2 GB of uncompressed TIS.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/rgn2area.py, tools/ie/formats.py]
tags: [build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Build size

## Goal
Shrink the build (dedupe tiles, palette TIS, or BIFC/compressed resources).

## Done when
Build size measured before and after; areas still load.

## Depends on
- Nothing: this task can start now.
