---
type: task
title: 'Items: the net and the magic thrown weapons have no special effect'
description: 'The record quantity of the DS2 Net, Javelin lightning and the +1 Chatchkas is an effect id that the port ignores, so a net does nothing when thrown.'
status: draft
task_state: done
parent: items-type-by-base-row
priority: 8
size: M
depends_on: [/tasks/items-type-by-base-row.md]
touches: [tools/items.py]
verify: [missile_item_effects, ds2_missile_item_effects]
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

## Result
Done 2026-12-17. DSUN.EXE casts the item's effect id - 1 at the creature hit (caster level 6) after every hit; DS1 +1 Chatkcha 121 = Produce Fire, DS2 Javelin lightning 33 = Lightning Bolt, Nets 137 = Hold Person, DS2 +1 Chatchka word +0x10 175 = Focus Heat (explained in item-conversion.md, Quantity). `tools/items.py` `WEAPON_EFFECTS` puts them on the thrown header, adds an "On hit:" line to the item text, and gives the Net a 0d0 thrown header. What the player notices: a creature hit by these weapons loses HP to fire or lightning beyond the weapon damage, and a thrown Net holds a person. Scenarios `missile_item_effects` (DS1: a physically immune Visitor loses HP to a +1 Chatkcha) and `ds2_missile_item_effects` (DS2: the Draxan loses HP to the +1 Chatchka and the Javelin, then the Net holds it, IE_HELD) pass and are proven against main. Melee weapons, bows and arrows: proposed [weapon-effect-ids-melee](/tasks/weapon-effect-ids-melee.md).
