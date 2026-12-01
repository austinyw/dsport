---
type: task
title: 'RANGE(party, placed object) != 999: "is it in this region"'
description: 'Lever handlers in D1RG1D (GPL 17) test RANGE(gname[5], name(-door)) != 999 before working their door; the translator skips the body, so the levers move but open nothing.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/translate/core.py]
tags: [conditions, doors, levers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T02:30:00Z
---

# RANGE(party, placed object) != 999: "is it in this region"

## Goal
The D1RG1D lever handlers work their doors: 2254 → 2177, 2267 → 2179, 2269 → 2183, 2276 → 2185, 2277 → 2187 (GPL 17@0x0261..0x02d5), and 2243's `RANGE(gname[5], name(-160))` branch.

## Context
- Found by [use-toggle-scenery](/tasks/use-toggle-scenery.md): the levers now visibly toggle when used, but each handler's body is skipped: TODO `condition: RANGE between objects the owner is not one of: RANGE(gname[5], name(-2177)); body skipped` (core.py).
- DS RANGE returns 999 when the two objects are not in the same region, so `!= 999` reads "the object is here". For a door placed in the handler's region (doors are never removed), that is a static true; for a creature, `Exists("DS<oid>")` or an area test may fit.
- 2277's body then tests `BITSNOOP(obj_special(0x28).0, 1)` (the used object's state, probably flag 0x40 = the lever's door `OpenState("DR2277",FALSE)`); check what 0x28 and field 0 are in [Translator internals](/translation/translator-internals.md).

## Done when
A scenario uses lever 2254 (see `use_toggle`) and sees door DR2177 change state.
