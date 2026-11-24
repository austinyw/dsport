---
type: task
title: 'USEWITH handlers as item-gated dialogue replies'
description: 'Turn USEWITH (use item X on object) handlers into BG2-style replies shown only while the party carries X.'
status: draft
task_state: in-progress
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

## Progress (session 7, paused; code committed as WIP, NOT yet verified by scenarios)
- Built: `core.usewith_pair` (USEWITH(a, b) is symmetric "use a with b"; normalised to (target, item) when exactly one is a converted item, in `actions._register` and `core.scan_usewith`), `ctx.usewith` / `ctx.usewith_handlers` / `ctx.click_dialogs` (driver.Ctx).
- bafbuild: W handlers are BCS blocks guarded by `UW<oid> = k` with tail `SetGlobal UW<oid> 0` (order -2); area objects with an info point get entry blocks (order -3, `usewith_entry`) that open `W<oid>` as Player1; U/K click guards accept `OR(2) Clicked / UW<oid> = -1` when the object has USEWITH.
- `bafbuild.write_usewith_dialogs` (called in build_game after translate_inits): creatures get a first root `usewith<oid>` ([Use item] / [Talk] via RealSetGlobalTimer DW<oid> + StartDialogNoSet / [Leave]) in every dialog they can have, or a `W<oid>` dialog if none; area objects get `W<oid>` ([Use item], [Use/Look] -> UW=-1, [Leave]).
- Last build: OK, 14 creature dialogs changed, 51 item dialogs written, no USEWITH TODOs left in the count.
- Next: run all scenarios; add a scenario (Pot of Water on the Delirious Man 319 / prisoner 318 in D1RG2A, and an object e.g. Slavepen key on a door 2151); fix what fails; document in object-triggers + click-interaction concepts; mark done.

## Approach
- Creatures: a root state that is true when the party has one of the registered items offers "[Use <item>]" replies (→ the handler, built like a talk handler) and "[Talk]"/"[Leave]" (→ the normal dialog root).
- Area objects (info points): the click starts a script dialog (`StartDialogOverride` as Player1, like script-started dialogs) with the same item replies, when a USEWITH handler is registered for that object.
- `T W<oid>` registrations already exist (`actions.ENTITY`, key includes the item).

## Done when
A scenario uses an item on a creature and on an object and sees the handler run; scenarios pass.

## Depends on
- [Translate GIVE/TAKE/SEARCH/DROP](/tasks/item-script-actions.md)
