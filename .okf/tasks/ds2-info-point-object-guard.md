---
type: task
title: 'DS2 handlers guarded by InMyArea of an info-point object never run'
description: 'Translated handlers that act on a non-actor object (an info point, e.g. object 1014 in D2RG32) get InMyArea("DS1014") / !StateCheck guards, which are always false since no actor has that name; D2RG3202 (GPL 301) never fires. Drop or replace the guard for objects placed as info points.'
status: draft
task_state: proposed
parent: ds2-request-codes-rest
priority: 4
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 handlers guarded by InMyArea of an info-point object

**Opened (agent, 2026-12-06):** from [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md). D2RG32's move trigger Move2 (D2RG3202, GPL 301@0x0078) has `InMyArea("DS1014")` and `!StateCheck("DS1014",2048)` in its condition. Object 1014 is placed only as info points `Obj1014_0` / `Obj1014_1` (its USE handler D2RG320B), with no actor or sensor host, so the guard is always false. In a harness run (start D2RG32 at [5700, 456], walk to [5880.456]), `InMyArea("DS1014")` was false and `F7_1014` stayed 0, while GF665 was set by another block. DS202's block has the same guard.

## Leads
- Find where bafbuild adds the per-object presence guard and skip it when the object id is a placed info point or door (no actor), or test the info point's presence differently.
- Once fixed, the scenario dropped from the parent fits here: walk into Move2 and expect `Global("F7_1014","GLOBAL",1)` (REQUEST 49 SET_FIELD 7 -> `F7_<oid>`).

## Done when
D2RG3202 fires in a scenario and sets `F7_1014`; the other guarded info-point handlers are checked.
