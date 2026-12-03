---
type: task
title: 'RANGE between a creature and a door or info point, neither the owner'
description: 'RANGE(name(-235), name(-1292)) in D1RG271A/D1RG271B (GPL 47@0x0b53, 2 TODO lines): 1292 is a door (DR1292) and info point, not a DS1292 creature; a mirror in the Zombie script could measure Range("DR1292", r).'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/driver.py, tools/translate/bafbuild.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T22:40:00Z
---

# RANGE between a creature and a door or info point, neither the owner

## Goal
`RANGE(name(-235), name(-1292)) < 7` (GPL 47@0x0b53, look handlers D1RG271A/D1RG271B in D1RG27) translates instead of skipping its body.

## Context
- Found by [range-creature-pair](/tasks/range-creature-pair.md): its creature-pair mirror (`DSRG<B>_<r>_<A>`, see "Creature-pair RANGE mirrors" in [Translator internals](/translation/translator-internals.md)) needs both sides to be creatures named `DS<oid>`. 1292 is a door `DR1292` (and info point `Obj1292_0`) in D1RG27.
- GemRB 0.9.5's `Range` trigger takes any Scriptable through `GetScriptableFromObject` (ship `Triggers.cpp` GameScript::Range), so the Zombie DS235's script could keep `Range("DR1292", r)` (a door's Pos; check it is the door's centre, not 0,0). `core.door_of` maps a `"DS<oid>"` to its door.

## Done when
A scenario in D1RG27 shows the mirror count follow the Zombie DS235 near/far from door 1292, and the 2 TODO lines are gone.
