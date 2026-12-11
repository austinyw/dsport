---
type: task
title: 'Difficulty: weapon breakage, build'
description: 'Build the 2e Dark Sun weapon breakage rule on Hard and Hideous: a wood/bone/stone/obsidian melee weapon that hits for maximum damage breaks 1 time in 20 into Broken Weapon, with a log message, in DS1 and DS2.'
status: draft
task_state: done
parent: difficulty-gear-degradation
priority: 5
size: M
depends_on: [/tasks/difficulty-gear-degradation.md]
touches: [tools/items.py, tests/scenarios/]
verify: [weapon_break, ds2_weapon_break]
tags: [rules, combat, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Difficulty: weapon breakage, build

## Why
[difficulty-gear-degradation](/tasks/difficulty-gear-degradation.md) found the rule in the 2e Dark Sun books and the user settled the rest (2026-12-11). This is the work.

## Spec (user, 2026-12-11; parent's "Answers" sections)
- **Rule** (DS box set Rules Book p. 51, Revised Campaign Setting p. 54): a successful attack that inflicts maximum damage has a 5 % (1 on 1d20) chance to break the weapon.
- **Levels**: Hard and Hideous (`DifficultyGT(3)`), the same chance on both; never on Easy or Balanced.
- **Eligible**: melee weapons of wood, bone, stone or obsidian (DS1 IT1R material, DS2 OBJEX `'ALL '` +4 material), not magical (`items.py` `magic`), not unbreakable (DS2 breakage threshold 255). Same rules in DS1 and DS2.
- **Never**: armour (left out), launchers (bows, slings, crossbows), thrown items and ammunition, magical or metal weapons.
- **Result**: the weapon becomes the game's own Broken Weapon item (DS1 record 1210 / base type row 93; DS2 record 13999), and a message goes to the message log (e.g. "<name>'s bone club shatters!", new TLK string).

## Do
- Tag the eligible items in `tools/items.py` for DS1 and DS2; check the Broken Weapon ITM exists in both builds.
- Mechanism (parent's "What this changes in the design"): an on-hit effect on each eligible weapon's melee header flags the wielder (opcode 187 LOCALS); a party script gated by `DifficultyGT(3)` rolls the break and swaps the equipped weapon for Broken Weapon with the message, clearing the flag on lower levels. GemRB can't see the damage roll, so the roll is the combined chance per hit, 1/20 x 1/(sides^dice), from one table in the code. A native route that sees the damage roll beats this if the 0.9.5 ship tree has one (check `gemrb-facts.md` first).

## Done when
Scenario (with the chance forced high, or the roll stubbed through the table): on Hard an eligible melee weapon breaks into Broken Weapon and the log shows the message; on Balanced it never breaks; a magical, metal, launcher or thrown weapon never breaks. DS1 and DS2 both covered. All scenarios pass.

## What was built (2026-12-11)
- `tools/items.py` `breakable` / `break_odds` / `write_break_table`: melee (equip bit 1), material `& 0x3F` in 0-3 (DS1 clubs and staves carry 128, DS2's club 64; bits 6-7 have no documented meaning), not magical, not DS2 breakage 255, not a Broken Weapon type (DS1 rows 93/107, DS2 row 21). DS1 12 weapons (1 in 80 to 1 in 320), DS2 13. Their melee header gets one on-hit effect, target self: opcode 282 SCRIPTINGSTATE10 = 1 for 3 s (GemRB `Item::GetEffectBlock` applies a hit's self-target effects to the attacker; a miss applies none). `dsbreak.2da`: ODDS per weapon (20 x sides^dice), BROKEN (DS1 `DI01210`, DS2 `DI13999`), MESSAGE (TLK "`<DSBRKPC>'s <DSBRKITEM> shatters!`").
- Design change from the parent (FYI): no opcode 187 LOCALS and no party BCS. A GUIScript timer, `gemrb/GUIScripts/darksun/DSWeaponBreak.py` (installed from `Game.py`, as DSRearAttack), counts the flag effects on each PC's equipped weapon with `GemRB.CountEffects` (source = the weapon) and rolls on Hard/Hideous. Python can't read an actor's LOCALS, and it can swap the item in its own slot (`RemoveItem` + `CreateItem`) and fill the message tokens, which a BCS can't do without per-item blocks. No native route sees the damage roll in 0.9.5.
- Scenarios `weapon_break` (DS1) and `ds2_weapon_break`: the roll stubbed to always succeed; Balanced counts hits but never rolls; Hard and Hideous break on the first hit into Broken Weapon in the same slot with the message; the metal, magical, launcher, thrown (and DS1 sling) test items are not in the table and carry no flag.
- Main hand only: off-hand follow-up [weapon-break-offhand](/tasks/weapon-break-offhand.md) (proposed).

Result: done (2026-12-11). Breakable melee weapons (DS1 12, DS2 13) flag hits; DSWeaponBreak.py rolls 1 in 20 x sides^dice per hit on Hard/Hideous and swaps the weapon for Broken Weapon with "<name>'s <weapon> shatters!". `weapon_break` and `ds2_weapon_break` pass and are proven (FAIL on main's game).
