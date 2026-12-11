---
type: task
title: 'Difficulty: wood, bone and obsidian weapons and leather armor degrade on Hard and Hideous'
description: 'On Hard and Hideous, non-magical wood/bone/obsidian weapons and leather armor get a small chance to degrade on use, and enough degradation breaks the item.'
status: draft
task_state: done
parent: difficulty-settings
priority: 5
size: L
depends_on: [/tasks/difficulty-settings.md]
touches: [tools/items.py, tests/scenarios/]
tags: [rules, combat, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:00:00Z
---

# Difficulty: wood, bone and obsidian weapons and leather armor degrade on Hard and Hideous

Split out of [difficulty-settings](/tasks/difficulty-settings.md) (2026-12-10). The level is picked in the Esc menu's Options view (Hard = slider 3, `Difficulty(4)` in scripts; Hideous = slider 4, `Difficulty(5)`).

## Why
Part of the umbrella's Hard level: Athas's poor materials wear out. Nothing degrades today.

## Do
- Native first ([rules direction](/decisions/ds-vs-gemrb.md)): check GemRB 0.9.5 for item breakage (ITM flags, item charges/depletion, on-hit effects in ITM headers) before scripting.
- Tag the eligible items in `tools/items.py` from the DS item records (material, not magical).
- A degradation counter with a small chance per hit, gated by `Difficulty(4)`/`Difficulty(5)`; the item breaks at the limit. The user sets the chance and limit.

## Done when
Scenario: on Hard an eligible weapon breaks after enough hits; on Balanced it never does; a magical or metal weapon never does.

## Findings (2026-12-11, GemRB 0.9.5 source in `gemrb-wt/ship`)
GemRB has no native wear that fits the spec (small chance per use, a counter, Hard/Hideous only, armour too). What it has:
1. **BG1 breakable weapons** (`gemrb.ini` `BreakableWeapons`, ours is 0 in `gemrb/override/gemrb.ini:80`): on a party member's melee *critical miss*, a weapon whose ITM header has recharge flag `IE_ITEM_BREAKABLE` (2, `Item.h:72`) breaks 1 time in 10 (`Actor.cpp:7531-7538`, about 0.5% per swing) into its ITM `ReplacementItem` (`Inventory::BreakItemSlot`, `Inventory.cpp:1716`). No counter, no difficulty gate (an ITM is static), no armour. The same flag also turns on BG1's load-screen clock shift (-2100 ticks) and chapter guess (`SaveGameIterator.cpp:68`).
2. **Charges as a counter**: every melee hit calls `UseItem(slot, -1)` (`Actor.cpp:7576`) -> `ChargeItem` -> `Item::UseCharge` (`Item.cpp:213`): a header with `Charges` N and depletion "break" loses one per hit and breaks at 0 (`Actor.cpp:9872-9878`, into `ReplacementItem`). Deterministic (every hit, no chance), on every difficulty, weapons only; the charges would show in the inventory.
3. **Opcodes**: `DrainItems` (0xf3) empties all charges at once (`Inventory::DepleteItem`); opcode 187 `fx_local_variable` *sets* a LOCALS value on the target (`FXOpcodes.cpp:5614`); opcode 265 adds to a GLOBAL (`FXOpcodes.cpp:7371`). Effects carry their own probability fields, so a chance per hit is native.

**Proposed design (a recommendation, for the user to accept or change):** each eligible weapon's melee header gets one extra effect, target self (the wielder), probability = the chance, opcode 187 setting LOCALS `DSWEAR` = 1. A party script (`DSWEAR.BCS`, PCs' free script slot) on `Difficulty(4)`/`Difficulty(5)` turns that flag into +1 on a per-item counter (`WEAR<n>` for the equipped item; on lower levels it just clears the flag), and at the limit runs `DestroyItem` + `CreateItem` of a broken variant (or nothing) and a message. Armour: the same script on `HitBy([ANYONE])` with `RandomNum`. Caveat: the counter belongs to the wielder, not the item instance (a club handed to another PC starts again at 0). The alternative with a real per-item counter is option 2 plus a script swapping every eligible item for a charged twin on Hard and back on lower levels; more items, more moving parts, still no chance per hit.

## Questions for the user
1. Which design: the proposed LOCALS/script one, option 1 (native BG1 breakage, all levels, weapons only), or option 2 (charges)?
2. The chance per hit (weapons) and per hit taken (leather armour), and the limit; the same on Hard and Hideous, or higher on Hideous?
3. What a broken item becomes: gone, or a "broken <item>" junk item (sellable? weight?). Any message ("Your bone club shatters")?
4. Eligibility: DS1 IT1R material 0 wooden, 1 bone, 3 obsidian (what about 2 stone?), DS2's OBJEX has its own material byte and a breakage threshold (+3, 255 unbreakable): use DS2's threshold there? Non-magical = `bonus` 0 and not special class 6 (as `items.py` `magic` already tests). Thrown/missile items (chatkcha, darts, sling stones) included?

The build work after the answer is [difficulty-gear-degradation-build](/tasks/difficulty-gear-degradation-build.md).

## Answers (user, 2026-12-11), and the rule books
The user: the rules come from the 2e Dark Sun books; a broken weapon becomes a generic broken weapon, armour just disappears (a message maybe, the user isn't sure); materials wood, bone, stone and obsidian; magic items and items listed as unbreakable never break; DS1 and DS2 get the same rules; thrown items are used up anyway, so they don't break; slings probably never break.

**The rule** (DS box set 1991, Rules Book p. 51 "Breaking Weapons"; the same in the Revised and Expanded Campaign Setting, p. 54, after TABLE XXIX):
> Obsidian, bone, and wood weapons are prone to breaking. Whenever a successful attack inflicts maximum damage, there is a 5% chance that the weapon will break, which is a roll of 1 on 1d20.

- One roll, no wear counter: a hit that rolls the weapon's maximum damage, then 1 in 20 it breaks. The material table puts stone with obsidian ("Stone, obsidian"), so stone counts.
- Neither book has a breakage rule for armour, leather or otherwise (searched both for armour breaking; the armour sections cover AC and heat only).
- Neither book states a difficulty: the task's own Hard/Hideous gate (umbrella [difficulty-settings](/tasks/difficulty-settings.md)) stays, the same chance on both.

**In the games' data**: DS1 has a "Broken Weapon" base type (IT1R row 93: melee, 1d1, weight 5) with item records 1210 and 13000; DS2 has record 13999 "Broken Weapon" (OBJEX row 21, special 6). Both are placed in the world as junk (`ref/opends` world dumps), so a break can turn the weapon into that item. No break message or in-combat breakage code is documented in `ref/opends`: DS2's engine has an item damage threshold (OBJEX `'ALL '` +3, 255 = unbreakable; `object-formats.md` row +3), used by its damage service for objects such as doors and chests; DS1's engine never read the column.

**What this changes in the design**: no counter, so the "the counter belongs to the wielder" caveat goes. The proposed route becomes: each eligible weapon's melee header gets an on-hit effect that flags the wielder (opcode 187 LOCALS), and the party script on `DifficultyGT(3)` rolls the break and swaps the weapon for Broken Weapon with a message. GemRB effects can't see the damage roll, and an effect's own probability is in whole percent, so the script rolls the combined chance per hit: 1/20 x 1/(sides^dice) (a d8 weapon: 1 in 160, about 0.6 %). Eligible: material wood/bone/stone/obsidian, not magical (`items.py` `magic`), not DS2 breakage 255, melee only (thrown items are used up; launchers: see below).

## Questions left for the user
1. **Armour**: the books have no armour breakage. Leave armour out (rule-book faithful), or keep leather armour breaking (disappears) as a house rule, and at what chance?
2. **Bows and slings**: the book rule says "weapons"; with a bow or sling the max-damage hit comes from the arrow or stone, which is used up anyway. Launchers never break (recommended, matches "slings never break")?
3. **Message**: none found in the data. Add one ("Your bone club shatters!", in the feedback log), or none?

## Answers, round 2 (user, 2026-12-11)
1. Armour never breaks: left out.
2. Launchers never break, bows included: melee weapons only.
3. Add a message in the message log when a weapon breaks (e.g. "<name>'s bone club shatters!").

Result: answered; the work is [difficulty-gear-degradation-build](/tasks/difficulty-gear-degradation-build.md) (promoted to open). The title still says "and leather armor": the spec is weapons only.
