---
type: task
title: 'Talkers with USE/LOOK handlers'
description: 'Creatures that have a talk handler and USE/LOOK handlers (7 TODO) need both reachable from one click.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/usewith-dialogue-replies.md]
touches: [tools/translate/bafbuild.py, tools/translate/driver.py]
tags: [interaction, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Talkers with USE/LOOK handlers

## Goal
Add "[Use]" / "[Look]" replies at the talk root, reusing the root-state machinery from the USEWITH task.

## Done when
The 7 TODOs are gone and a scenario reaches a USE handler of a talker.

## Depends on
- [USEWITH handlers as item-gated dialogue replies](/tasks/usewith-dialogue-replies.md)
