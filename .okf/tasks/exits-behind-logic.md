---
type: task
title: 'Exits behind deeper logic'
description: '12 regions have exits whose handlers do more than TELEPORT; find and connect them.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/exits.py]
tags: [areas, exits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Exits behind deeper logic

## Goal
Result (2026-11-26): done as far as this task goes. The 12 exit-less regions exit through dialogs ("Do you wish to enter?" ASK_YES_NO prompts, destination menus); with ASK_YES_NO translated ([Dialog translation](/translation/dialog-translation.md)) `tools/reach.py` finds 30 of 32 areas reachable from D1RG2A (was 5). Left: D1RG1C/1D (the castle), entered from 1E through GPL 195 (portcullis plot: READORDERS/SET_OTHER conditions) → [The other object register](/tasks/other-object-register.md). Scenario `yes_no_exit` travels region 26 → 28.

Every region is reachable as in DS1.

## Done when
All regions have their exits; scenarios travel the new ones.

## Depends on
- Nothing: this task can start now.
