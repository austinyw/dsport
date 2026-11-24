---
type: task
title: 'Oversized and recursive dialogs'
description: 'Six dialogs exceed the budgets and six hit recursion (Announcer G0040001, G0720001, G0290001, G2010001, G1680001, G1900001).'
status: draft
task_state: open
priority: 2
size: L
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/plain/dsrc.py]
tags: [dialog, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Oversized and recursive dialogs

## Goal
All talk handlers produce complete dialogs.

## Approach
Split via EXTERN into several DLGs at MENU boundaries, or raise budgets with better widening; find the recursion sources.

## Done when
No dialog reports too-big/recursion; dlint is clean for them.

## Depends on
- Nothing: this task can start now.
