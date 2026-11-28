---
type: task
title: 'CHARNAME in replies'
description: 'Reply text shows <CHARNAME> literally; DS used the player name as a reply.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/ie/formats.py, gemrb/override/gemrb.ini, tests/scenarios/charname_reply.json]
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

Result (2026-11-27): done with GemRB's own mechanisms. TLK entries holding a `<TOKEN>` get flag 4 (`tools/ie/formats.py` `write_tlk`), so GemRB resolves them in replies too, and `CharNameIsGabber = 1` makes `<CHARNAME>` the talking PC. Scenario `charname_reply` (prisoner greeting branch 3): the reply shows "Jora the Seeker". Details in [Dialog translation](/translation/dialog-translation.md).

## Done when
The prisoner scenario shows a name, not the token.

## Depends on
- Nothing: this task can start now.
