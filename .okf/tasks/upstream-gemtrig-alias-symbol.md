---
type: task
title: 'Upstream: gemtrig.ids aliases of an existing trigger are not added to the trigger symbol table'
description: 'SetupOverrideTriggers calls triggersTable->AddSymbol only when no trigger is set at that code, so a gemtrig.ids name that aliases an existing trigger cannot be used in compiled script text (ParseText looks names up in triggersTable).'
status: draft
task_state: proposed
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

## Done when
Either a reproduction on the demo game and a fix branch ready, or a note here why it never matters, and the task closed.