---
type: task
title: 'USEWITH handlers as item-gated dialogue replies'
description: 'Turn USEWITH (use item X on object) handlers into BG2-style replies shown only while the party carries X.'
status: draft
task_state: open
priority: 1
size: M
depends_on: [/tasks/item-script-actions.md]
touches: [tools/translate/bafbuild.py, tools/translate/driver.py, tools/translate/dlgbuild.py]
tags: [items, interaction, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# USEWITH handlers as item-gated dialogue replies

## Goal
The 82 USEWITH registrations (59 TODO) work through dialogue, as the user chose ([Click interaction model](/decisions/click-interaction-model.md)).

## Approach
- Creatures: a root state that is true when the party has one of the registered items offers "[Use <item>]" replies (→ the handler, built like a talk handler) and "[Talk]"/"[Leave]" (→ the normal dialog root).
- Area objects (info points): the click starts a script dialog (`StartDialogOverride` as Player1, like script-started dialogs) with the same item replies, when a USEWITH handler is registered for that object.
- `T W<oid>` registrations already exist (`actions.ENTITY`, key includes the item).

## Done when
A scenario uses an item on a creature and on an object and sees the handler run; scenarios pass.

## Depends on
- [Translate GIVE/TAKE/SEARCH/DROP](/tasks/item-script-actions.md)
