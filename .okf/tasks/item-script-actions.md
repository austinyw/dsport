---
type: task
title: 'Translate GIVE/TAKE/SEARCH/DROP'
description: 'Map the GPL item operations to IE actions and triggers in dialogs and scripts.'
status: draft
task_state: open
priority: 1
size: M
depends_on: [/tasks/item-itm-conversion.md]
touches: [tools/translate/actions.py, tools/translate/core.py, tools/translate/dlgbuild.py, tools/translate/bafbuild.py]
tags: [items, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Translate GIVE/TAKE/SEARCH/DROP

## Goal
Remove the GIVE/TAKE/SEARCH/DROP TODOs (186/92/173/26 uses in DS1 GPL).

## Context
Semantics: [Dark Sun data formats](/reference/dark-sun-data-formats.md) (GPL item ops). Calls inside `ACCUM <=` run when the ACCUM statement runs ([GPL semantics](/translation/gpl-semantics.md)); today ACCUM only stores the expression, so the side effect is lost.

## Approach
- On ACCUM, emit the actions of side-effecting calls in the expression and replace each call by its result; add a `('trig', text)` expression node that `core.formula` turns into a literal.
- GIVE from 9999 → `GiveItemCreate("DI…",<to>,n,0,0)` (drops when full, so treat the `GIVE()==0` failure branch as not taken and skip its CLONE/DROP); GIVE from a named object → `ActionOverride(obj,GiveItem(…))` when its CRE carries the item, else GiveItemCreate.
- TAKE from the party to 9999 → `DestroyPartyItem` (count 32767 → all); to an object → `ActionOverride(obj,TakePartyItemNum/TakePartyItemAll)`.
- SEARCH(32766, …field[72](4)=name(-id)) → `PartyHasItem("DI<id>")`.
- DROP(32767,32767,who) → `DropInventory()` for who (32766 → each PC); a single-item DROP stays TODO.

## Done when
TODO counts for these ops drop to the computed-item cases; a scenario fills the water jug (GPL 137 @0x1f72) or another GIVE/TAKE dialog and checks the inventory with PartyHasItem.

## Depends on
- [Convert DS items to ITM with icons](/tasks/item-itm-conversion.md)
