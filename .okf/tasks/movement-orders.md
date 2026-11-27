---
type: task
title: 'Movement orders: FOLLOW, GO, FLEE'
description: 'Translate the DS order opcodes FOLLOW/GO/FLEE (and record every order in its order variable, so READORDERS tests see it).'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/readorders-conditions.md]
touches: [tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/driver.py, tools/translate/core.py, tests/scenarios/follow_order.json]
tags: [translator, objects, movement]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T12:00:00Z
---

# Movement orders: FOLLOW, GO, FLEE

## Goal
Map the untranslated order opcodes (about 125 FOLLOW, 45 GO, 12 FLEE TODOs: "no mapping for ...") and make every order action the port emits also write the object's order variable.

Result (2026-11-27): FOLLOW → MoveToObject + a follow loop in the follower's own script (GemRB has no lasting follow action), GO → MoveToObject, FLEE → RunAwayFrom(Player1,150); HUNT/GOXY/GO/FLEE/FOLLOW all set OR<oid>. "No mapping" TODOs 191 → 0 (63 computed-object lines left, mostly FOLLOW of gname[8] in GPL 47). Orders are not reset when they complete. Scenario `follow_order`. Details in [Translator internals](/translation/translator-internals.md) (order actions).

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
