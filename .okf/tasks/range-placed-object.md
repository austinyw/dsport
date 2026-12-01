---
type: task
title: 'RANGE(party, placed object) != 999: "is it in this region"'
description: 'Lever handlers in D1RG1D (GPL 17) test RANGE(gname[5], name(-door)) != 999 before working their door; the translator skips the body, so the levers move but open nothing.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tools/translate/bafbuild.py, tests/scenarios/use_toggle.json, tests/scenarios/set_door.json]
tags: [conditions, doors, levers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T02:30:00Z
---

# RANGE(party, placed object) != 999: "is it in this region"

## Goal
The D1RG1D lever handlers work their doors: 2254 → 2177, 2267 → 2179, 2269 → 2183, 2276 → 2185, 2277 → 2187 (GPL 17@0x0261..0x02d5), and 2243's `RANGE(gname[5], name(-160))` branch.

**Result (2026-12-01):** done. RANGE presence tests against a door are constant, against other objects `InMyArea` + alive; `BITSNOOP(door.0, 1)` → `OpenState(..,FALSE)`; SET_DOOR resolves `NUMTONAME(lnum[0])`. All five levers now open a closed gate and close an open one; 2243's branch translates up to `SETRECORD .75` (no mapping, separate). Scenario `use_toggle` sees DR2177 open and close. Behaviour change: lever 2268 (door 2181) now also turns guards 260/108 hostile when they are in the region, as in DS; `set_door` removes them first to test the door alone. Details in [Translator internals](/translation/translator-internals.md).

## Context
- Found by [use-toggle-scenery](/tasks/use-toggle-scenery.md): the levers now visibly toggle when used, but each handler's body is skipped: TODO `condition: RANGE between objects the owner is not one of: RANGE(gname[5], name(-2177)); body skipped` (core.py).
- DS RANGE returns 999 when the two objects are not in the same region, so `!= 999` reads "the object is here". For a door placed in the handler's region (doors are never removed), that is a static true; for a creature, `Exists("DS<oid>")` or an area test may fit.
- 2277's body then tests `BITSNOOP(obj_special(0x28).0, 1)` (the used object's state, probably flag 0x40 = the lever's door `OpenState("DR2277",FALSE)`); check what 0x28 and field 0 are in [Translator internals](/translation/translator-internals.md).

## Done when
A scenario uses lever 2254 (see `use_toggle`) and sees door DR2177 change state.
