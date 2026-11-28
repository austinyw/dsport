---
type: task
title: 'Dialog portrait gaps: user review'
description: 'List every dialog speaker that DS gives no portrait, with a screenshot each, so the user can pick a new portrait or reuse an existing one.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/dialog-speaker-portraits.md]
touches: [tools/portrait_gaps.py, tests/scenarios/]
tags: [dialog, portraits, review]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T21:00:00Z
---

# Dialog portrait gaps: user review

## Goal
User (2026-11-27): "we'll make a portrait for all the ones missing one or reuse a different one". The user reviews each one.

## Context
- From [Dialog speaker portraits](/tasks/dialog-speaker-portraits.md) (2026-11-27): 159 of 169 talk speakers get a DS portrait. Of the speakers placed in an area, only the Serf (D1C00066, dialog G0600001, D1RG26) has none; the other 9 are speakers placed in no area. Script-started dialogs (no talk handler) are not counted yet: their speaker may also lack one.

## Approach
- After [Dialog speaker portraits](/tasks/dialog-speaker-portraits.md): list every creature/object that starts a dialog and has no portrait (name, region, object id, dialog, first line).
- Give the user a review page: one row per speaker with a harness screenshot of the talk and a column for the choice (a PORT id to reuse, or "new").
- Record the choices in a committed table the build reads (portrait per speaker); the "new" ones become a portrait-art task.
- Set `task_state: needs-user` while the user fills it in.

## Done when
The review list exists and the user's choices are applied (a scenario shot shows a reused portrait); all scenarios pass.

## Depends on
- [Dialog speaker portraits](/tasks/dialog-speaker-portraits.md)
