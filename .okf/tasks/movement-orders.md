---
type: task
title: 'Movement orders: FOLLOW, GO, FLEE'
description: 'Translate the DS order opcodes FOLLOW/GO/FLEE (and record every order in its order variable, so READORDERS tests see it).'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/readorders-conditions.md]
touches: [tools/translate/actions.py]
tags: [translator, objects, movement]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T12:00:00Z
---

# Movement orders: FOLLOW, GO, FLEE

## Goal
Map the untranslated order opcodes (about 125 FOLLOW, 45 GO, 12 FLEE TODOs: "no mapping for ...") and make every order action the port emits also write the object's order variable.

## Context
[READORDERS conditions](/tasks/readorders-conditions.md) reads `core.order_var(oid)` (`OR<oid>`, the DS order kind, `core.ORDER_KIND`: Flee 1, Fetch 10, Follow 11, Go 13, Goxy 15, Hunt 18). Nothing writes it yet, so every READORDERS test sees "no orders": `READORDERS(x) == 11` (the most tested: "is x following the party?", GPL 47, 195) is false. Read [Translator internals](/translation/translator-internals.md) (orders).

## Approach
- FOLLOW(target, who): `who` follows `target` (gname[5] = the active member). GemRB candidates: `ProtectObject(target, range)` (keeps following), `FollowObjectFormation`; check how a creature's own resumed script blocks interrupt it.
- GO(target, who), FLEE(who): move to / away from (`RunAwayFrom`). 
- Append `core.order_set(oid, kind)` to GOXY, HUNT and the new ones when the object id is known. An order that completes (GOXY arrived, FLEE done) ends in DS (noorders triggers fire); decide whether to reset the variable to 0 there (the NOORDERS trigger translation knows when).
- Initial orders of placed objects (a follower placed already following?) are unknown: check the object records.

## Done when
FOLLOW/GO/FLEE TODOs drop; a scenario shows a FOLLOW making a `READORDERS == 11` block run (GPL 47 or the D1RG1E move box, GPL 195).

## Depends on
- [READORDERS conditions](/tasks/readorders-conditions.md).
