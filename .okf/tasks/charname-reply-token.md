---
type: task
title: 'CHARNAME in replies'
description: 'Reply text shows <CHARNAME> literally; DS used the player name as a reply.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/translate/core.py, gemrb/GUIScripts/darksun/]
tags: [dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# CHARNAME in replies

## Goal
The token resolves to the active PC name in replies.

## Done when
The prisoner scenario shows a name, not the token.

## Depends on
- Nothing: this task can start now.
