---
type: task
title: 'Malformed BashDoor line in action.ids'
description: 'gen_ids.py writes a malformed BashDoor(''0'':Object*) line (baf.py skips it).'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/gen_ids.py, gemrb/override/action.ids]
tags: [ids]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Malformed BashDoor line in action.ids

## Goal
action.ids has a valid BashDoor signature.

## Done when
Regenerated ids; baf_roundtrip passes.

## Depends on
- Nothing: this task can start now.
