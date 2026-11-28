---
type: task
title: 'TRANSFORM copies keep the template allegiance'
description: 'Creatures made by TRANSFORM (REQUEST 9) come from the template CRE with its default allegiance and script name, so the hostile drummers in D1RG02 come out neutral.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/core.py, tools/translate/driver.py, tests/scenarios/hostile_turn.json]
tags: [translator, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T19:00:00Z
---

# TRANSFORM copies keep the template allegiance

## Goal
A creature that TRANSFORMs into a copy of object N has N's current allegiance, so hostile templates give hostile copies.

Result (2026-11-27): DS does not copy the live allegiance (a fresh OJFF object); it sets the copies afterwards with SET_ALLEGIANCE on OTHER, which reaches all objects of the id. TRANSFORM now sets OTHER, and SET_ALLEGIANCE on a TRANSFORM/CLONE template sets AL<oid>, which the shared DS<oid> script applies to each instance. `hostile_turn` expects 12 hostile (9 before). See [Translator internals](/translation/translator-internals.md).

## Context
Found while working on [Talk handlers without text](/tasks/no-text-talk-handlers.md). With the sacrifice killed (GF252), GPL 59@0x05a8 TRANSFORMs every drummer (322-325) within range 12 into object 248 after 248 was made hostile. Our translation is `CreateCreatureObjectOffset("D1C00248","DS322",[0.0])` + `DestroySelf()` (see [Translator internals](/translation/translator-internals.md)). The new creature has the CRE's allegiance and script name DS248, so:
- the copies are not hostile, and the ChangeEnemyAlly("DS248",255) that ran before them does not reach them;
- `Allegiance("DS248",..)` can match a copy (scenario `hostile_turn` now checks DS248_2 for that reason).
The `RANGE(..) < 12` conditions are untranslatable and assumed true, so all four drummers transform.

## Approach
Check in DS (yuan-ti reference) whether TRANSFORM copies the template's live state. If so, after the create, give the copy the template's allegiance: e.g. a per-template global set by SET_ALLEGIANCE that the copy's script applies on its first run, or EA set in the CRE when the template's allegiance is changed only in one place. Prefer a native mechanism ([Working rules](/project/working-rules.md)).

## Done when
`hostile_turn` also expects the transformed drummers to be hostile.

## Depends on
- Nothing: this task can start now.
