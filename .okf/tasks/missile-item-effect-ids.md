---
type: task
title: 'Items: the net and the magic thrown weapons have no special effect'
description: 'The record quantity of the DS2 Net, Javelin lightning and the +1 Chatchkas is an effect id that the port ignores, so a net does nothing when thrown.'
status: draft
task_state: in-progress
parent: items-type-by-base-row
priority: 8
size: M
depends_on: [/tasks/items-type-by-base-row.md]
touches: [tools/items.py]
tags: [items, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Items: the net and the magic thrown weapons have no special effect

**Why:** found in [items-type-by-base-row](/tasks/items-type-by-base-row.md). On missile weapons whose base row lacks flag 0x02 the record quantity is not a count (`items.quantity_counts`): DS2 Javelin lightning DI30023 has 33 (the Lightning Bolt spell id), the Nets DI00708/DI00735 137, +1 Chatchka DI31213 199, DS1 +1 Chatkcha DI02646 121. The ITMs carry none of these effects. The Net has no damage dice, so its ITM has no ability at all and cannot be thrown; a DS2 creature (D1C00009) carries DI00735.

## Do
- Find in DSUN.EXE (both games) what the attack does with the quantity of these items (33 matches the spell table, 137 would be Slay Living there, so the ids may be another table for some).
- Give the ITMs the matching on-hit or use effects, and the Net an ability.

## Done when
Each item's id is explained in the item concept, and a scenario per game shows the effect of a hit.
