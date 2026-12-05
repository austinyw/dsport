---
type: task
title: 'Upstream: gemtrig.ids aliases of an existing trigger are not added to the trigger symbol table'
description: 'SetupOverrideTriggers calls triggersTable->AddSymbol only when no trigger is set at that code, so a gemtrig.ids name that aliases an existing trigger cannot be used in compiled script text (ParseText looks names up in triggersTable).'
status: draft
task_state: done
priority: 9
size: S
parent: upstream-trigger-override-false-alarm
tags: [gemrb, upstream, scripts, ids, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Upstream: gemtrig.ids aliases of an existing trigger are not added to the trigger symbol table

Found by `/code-review medium` on [upstream-trigger-override-false-alarm](/tasks/upstream-trigger-override-false-alarm.md) (pre-existing, not reproduced).

## Context
- `core/GameScript/GameScript.cpp` `SetupOverrideTriggers`: `triggersTable->AddSymbol(trName, triggerID)` runs only in `else if (!triggers[i])`. If `trigger.ids` already defines code N and `gemtrig.ids` gives code N another name, that name is not in `triggersTable`, and `ParseText.cpp` (~line 477) looks trigger names up only there.
- `SetupOverrideActions` has the same shape for `actionsTable`.

## Goal
Decide whether this is a real problem for any game (does any shipped gemtrig.ids/gemact.ids entry rename a code a stock trigger.ids/action.ids already has?) and, if so, prepare an upstream PR per [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Outcome (2026-12-05): never matters for shipped data, no upstream PR
- **Actions are not affected.** `ParseText.cpp` (~line 506) looks an action name up in `overrideActionsTable` first and only then in `actionsTable`, so a gemact.ids alias always compiles. Only triggers go through `triggersTable` alone.
- **Triggers: no shipped alias.** Compared every gemtrig.ids GemRB ships (`unhardcoded/{shared,bg1,iwd2,pst,bgee,bg2ee}`) with the stock `trigger.ids` read from the installed games' `chitin.key`/BIFs (a throwaway KEY/BIF reader; codes compared masked with 0x3fff, as the engine does):
  - IWD (GOG, uses `shared`): no shared code is in its trigger.ids.
  - IWD2 (GOG, own file): none of its 0x40ff-0x4120 codes is in its trigger.ids.
  - BG1 (own file, checked against BG:EE as proxy): 0x4076-0x407D exist there only under the same names, so the names are already in `triggersTable`. Original BG1 lacks those codes, so they are added.
  - BG2/ToB (`shared`): its IESDP list stops before 0x40E0 (gemrb-id-tables.md, `EXTRA_TRIGGERS`), so every shared code is free and gets `AddSymbol`. ToBEx installs add the same names at the same codes.
  - BG:EE/BG2:EE: their gemtrig.ids are empty.
  - PST (own file, `0x40c0 OR`): original PST's trigger.ids has nothing at 0x40c0 (commit 7e90229b2 says to add OR there by hand to compile `baldur.baf`), so `AddSymbol` runs. PST:EE's trigger.ids has `0x40c0 FallenPaladin`, the only collision found, but GemRB has no `pstee` unhardcoded set, so that pair is never loaded together.
- The only way to hit the gap is a mod-supplied gemtrig.ids that renames an existing code. That is an id clash which GemRB already logs (`X overrides existing trigger N Y`), and the clash is the real problem there: the old name then silently runs the new function. Adding the alias name to `triggersTable` would not fix that, so an upstream change isn't worth a PR.

## Done when
Either a reproduction on the demo game and a fix branch ready, or a note here why it never matters, and the task closed.