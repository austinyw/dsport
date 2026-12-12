---
type: task
title: 'Psionics: Animal Affinity and Body Weaponry set the natural attack''s dice'
description: 'DS sets the natural (unarmed) attack to at least 1d10 / 2d4; the port gives +4 / +3 damage on every attack, armed or not. A timed fist item (opcode 143 with a duration) may give the exact dice.'
status: draft
task_state: proposed
parent: psionics-pm-exact-amounts
priority: 5
size: S
depends_on: [/tasks/psionics-pm-exact-amounts.md]
touches: [tools/spells.py, tools/items.py, tests/scenarios]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Psionics: Animal Affinity and Body Weaponry set the natural attack's dice

**Opened (agent, 2026-12-12):** found by [psionics-pm-exact-amounts](/tasks/psionics-pm-exact-amounts.md).

## Finding
- **145 Animal Affinity / 151 Body Weaponry**: DS sets the natural attack's damage to at least 1d10 / 2d4 (yuan-ti `Battle.Attacks.cs`); the port's `DSPS145` / `DSPS151` give +4 / +3 damage (opcode 73) on every attack, armed or not ([Psionics](/gameplay/psionics.md), "Port effects").
- GemRB's opcode 143 (CreateItemInSlot) with a duration removes the item when it expires (0.9.5 `FXOpcodes.cpp` `fx_create_item_in_slot` → `MaybeTransformTo(fx_remove_item_ref)`). A 1d10 / 2d4 fist item in the fist slot for the hour would give the exact dice, unarmed only.

## Do
- Build two fist items (as `items.natural_weapon` does for creatures) and put them in the fist slot with opcode 143 for the hour; check what slot number the darksun type's fist slot has and that GemRB gives the PC its default fist back when the effect ends (and after a save/load in between).
- "At least": a creature whose natural weapon is already better keeps it (check the CRE's natural weapon is not in the fist slot, or skip the power for it).

## Done when
A scenario shows the user's unarmed damage within 1d10 / 2d4 during the power and the default fist after it ends; or the concept says why it stays +4 / +3.

## Why
DS's rule makes these powers useful only unarmed; the port's flat bonus also boosts weapon attacks, which DS never does.
