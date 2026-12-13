---
type: task
title: 'Launchers never find their ammo: set the bow/sling header''s arrow/bullet qualifier'
description: 'items.ext_header writes the arrow/bolt/bullet words (ext header 0x2A-0x2F) only for ammo headers (kind 2); a launcher header (kind 4) gets all zero, and GemRB 0.9.5 then makes it a crossbow (ITMImporter: no qualifier + ITEM_AT_BOW -> PROJ_BOLT). So a Bow or Sling never equips Arrows or Bullets; the shot uses the launcher header alone and consumes no ammo.'
status: draft
task_state: done
parent: ranged-material-to-hit-once
priority: 2
size: S
depends_on: []
touches: [tools/items.py]
tags: [ds1, ds2, items, combat, fidelity]
---
**Opened (agent, 2026-12-12):** found while working on [ranged-material-to-hit-once](/tasks/ranged-material-to-hit-once.md). In `tools/items.py` the weapon loop calls `ext_header(..., launcher if kind == 2 else 0, ...)`, so launcher headers (kind 4) get qualifier 0. GemRB 0.9.5 `ITMImporter.cpp` (about line 337) turns "no qualifier on an ITEM_AT_BOW header" into `PROJ_BOLT` (Nordom's crossbow hack), and `Inventory::FindRangedProjectile` matches `ammo qualifier & launcher qualifier`: Arrows (PROJ_ARROW) and Bullets (PROJ_BULLET) never match a Bow or Sling. Seen live (gemrb-live, main's DS1 build): Bow DI01017 in the weapon slot with Arrows DI01070 in the quiver gives `GetEquippedAmmunition(1) == -1` and `GetCombatDetails` hits with the bow's own header (Slot 10, 1d4). Worse, with game ticks between equipping and reading (gemrb-live on main's DS2 build, and this branch's harness): Bow DI00700 alone reads as a ranged attack (1d8, Ability 0, its -3 as Generic 3), but Bow + Arrow DI00701 in the quiver reads 1d4, Ability -2 (the melee strength modifier, as with a longsword), Generic 0, `GetEquippedAmmunition -1`: the PC seems to fall back to fists. Not yet checked with a real attack.
**Justification:** a PC with a bow and arrows may punch instead of shoot; at best bows and slings fire without using ammo. Crossbows only work by accident.
## Do
- Give each launcher header its type's qualifier word (bow -> arrow, crossbow -> bolt, sling -> bullet) and check with a scenario that the Bow equips Arrows (`GetEquippedAmmunition`) and that a real shot uses up one arrow.
- DS1 ammo has no weapon header at all (its IT1R equip bits are 8 only, so `BaseType.is_weapon` is false) and `FindRangedProjectile` reads the ammo's header 0: DS1 Arrows/Bullets need a type-2 header too. DS2's Arrow (DI00701) has one.
- Check which item's damage DSUN uses for a shot (DS1 612E:1359 / DS2 ovr4 0x5C6FA: the hand item `[bp-2]`, so probably the launcher's dice), and whether the ammo header should carry it. Ammo to-hit is already 0 ([ranged-material-to-hit-once](/tasks/ranged-material-to-hit-once.md)).
## Done when
A Bow fires Arrows and a Sling fires Bullets in both games, using up the ammo, with damage matching DSUN; scenario check. In each game the scenario also checks that a Bow-plus-Arrows shot (`GetEquippedAmmunition` >= 0) reads the launcher's material to-hit penalty exactly once (DS2: wooden Bow DI00700 + Arrow DI00701 gives -3, not -6 or 0), the shot check moved here from [ranged-material-to-hit-once](/tasks/ranged-material-to-hit-once.md).

**Result (agent, 2026-12-13):** bows now fire arrows in both games. `items.py`: a launcher header (type 4, `uses_ammo`: equip 0x08, only the bows) gets its ammo's qualifier word (arrow); every ammo item (DS1 Arrows too, which had no header) gets a type-2 header that needs a bow, is an arrow, carries the launcher's dice (`launcher_dice`: every bow is 1d8) with no damage or to-hit bonus (DSUN's damage routine, DS2 ovr4 file 0x5CE80, reads sides/dice/bonus from the attack item = the hand item only; GemRB rolls the ammo header and adds the launcher header's bonuses), and 1 charge with depletion 2 (GemRB `Item::UseCharge` never depletes a 0-charge header; first run used up no arrows, 20 -> 20). Scenarios `launcher_ammo_shot` (DS1 Bow DI01017 + Arrows DI01070: GetEquippedAmmunition >= 0, 1d8 +0, no to-hit modifier, a real attack on a Dark Spider hits and uses up arrows) and `ds2_launcher_ammo_shot` (Bow DI00700 + Arrow DI00701: ammo equipped, 1d8 with LauncherDmgBon -2, to-hit -3 once, shots on a Draxan use up arrows) PASS. Not done: slings firing bullets: neither game has bullets or bolts, and slings (equip 0x02, no ammo bit) are self-contained, so they stay type-2 headers needing no ammo. Follow-up proposed: [thrown-weapons-never-used-up](/tasks/thrown-weapons-never-used-up.md).
verify: [launcher_ammo_shot, ds2_launcher_ammo_shot, ranged_to_hit_launcher, ds2_ranged_to_hit_launcher]
