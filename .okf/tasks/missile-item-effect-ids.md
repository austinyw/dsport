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
Done 2026-12-17. DSUN.EXE casts the item's effect id - 1 at the creature hit (caster level 6) after every hit; DS1 +1 Chatkcha 121 = Produce Fire, DS2 Javelin lightning 33 = Lightning Bolt, Nets 137 = Hold Person, DS2 +1 Chatchka word +0x10 175 = Focus Heat (explained in item-conversion.md, Quantity). `tools/items.py` `WEAPON_EFFECTS` puts them on the thrown header, adds an "On hit:" line to the item text, and gives the Net a 0d0 thrown header. What the player notices: a creature hit by these weapons loses HP to fire or lightning beyond the weapon damage, and a thrown Net holds a person. Scenarios `missile_item_effects` (DS1: a physically immune Visitor loses HP to a +1 Chatkcha) and `ds2_missile_item_effects` (DS2: the Draxan loses HP to the +1 Chatchka and the Javelin, then the Net holds it, IE_HELD) pass and are proven against main. After verifier fail 1 (2026-12-18) both also read the item descriptions players see in the inventory ('On hit: Produce Fire' on DI02646; 'On hit: Focus Heat / Lightning Bolt / Hold Person' on DI31213, DI30023, DI00708), and the DS2 one orders the netted Draxan, with Player1 walked up to it, to walk 150 px away: it stays put and nobody loses HP for 5 s (on main it walks off and hits Player1). Re-proven against main on 2026-12-18. The DS1 description check runs last: put first it moved the attack late enough that a dialog in D1RG2A blocked it. Melee weapons, bows and arrows: proposed [weapon-effect-ids-melee](/tasks/weapon-effect-ids-melee.md).

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: The change has a visible part that no scenario observes. describe() now adds an 'On hit: Produce Fire / Lightning Bolt / Hold Person / Focus Heat' line to the item description players read in the inventory, and nothing checks that text: `git grep "On hit" -- tests/` finds no match. Add an expect to missile_item_effects and ds2_missile_item_effects that reads the item's description (for example GemRB.GetItem(res)['ItemDesc'] through GemRB.GetString) and checks it contains the 'On hit: <name>' line, at least for DI02646 in DS1 and for DI30023, DI31213 and DI00708 in DS2. Also prefer checking the Net's hold as players see it, not only the IE_HELD stat: for example, after CheckStat(IE_HELD), check that the Draxan does not move or attack for a few seconds while the party stands next to it. Then re-prove both scenarios against main.

- check-done-when: pass - The diff to item-conversion.md explains each id (DS1 121 Produce Fire, DS2 33 Lightning Bolt, 137 Hold Person, +0x10 175 Focus Heat). My runs passed: `harness.py missile_item_effects` gave PASS 2/2 (Visitor lost HP to Produce Fire) and `harness.py ds2_missile_item_effects --ds2` gave PASS 5/5 (Focus Heat and Lightning Bolt HP loss, Net hold).
- check-scenarios: pass - Both new scenarios order Player1 to Attack, the same order a click on the creature gives, and the effect comes through the real combat hit (combat log in my run: 'Ar'Anda -> Draxan: Immune' followed by elemental 'Damage (15 unknown)'). The expects read the target's HP and IE_HELD, which the scenario never sets to those values (it sets 999 HP and checks for less).
- check-behavior: fail - The HP loss from Produce Fire, Focus Heat and Lightning Bolt is observed and passed in my runs, but `git grep "On hit" -- tests/` finds no scenario checking the new 'On hit: <effect>' line that describe() adds to these items' description text, and the Net's hold is checked only as the IE_HELD stat, not as the Draxan stopping its actions.
- check-loosened: pass - `git diff main...HEAD --stat` shows only two new scenario files under tests/ and no edits to existing ones, and receipt.py --loosened lists nothing.
- check-todo-delta: n/a - The change is in tools/items.py, the item converter, not a ds1_*/ds2_* script translator or a script patch.
- check-followups: pass - The only filed task is weapon-effect-ids-melee.md (melee weapons, bows and arrows). It is new scope beyond this task's thrown missile weapons and is not one of its Done-when lines.
