---
type: task
title: 'Items: melee weapons, bows and arrows ignore their effect id'
description: 'DSUN.EXE casts every attack item''s effect id at the creature hit; the port does it only for the non-stacking missile weapons, so the Terror Blade, Blackmace, Life Stealer, magic bows and DS2''s special arrows hit without their effect.'
status: draft
task_state: proposed
parent: missile-item-effect-ids
priority: 5
size: M
depends_on: [/tasks/missile-item-effect-ids.md]
touches: [tools/items.py]
tags: [items, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Items: melee weapons, bows and arrows ignore their effect id

**Why:** found in [missile-item-effect-ids](/tasks/missile-item-effect-ids.md). The hit routine (DS1 file 0x58B63, DS2 0x5D20D) casts the attack item's effect id - 1 (DS1 instance byte +0x0F, DS2 word +0x10) at the creature hit, caster level 6, for every weapon, not only thrown ones. `items.WEAPON_EFFECTS` ports it for the four non-stacking missile weapons only. Weapons with a nonzero id (from `item_records.json`; DS1 `flags`, DS2 `mirror`):
- DS1: +2 Terror Blade 120 (Poison), +2 Dark Flame 2, +2 El's Drinker 40, +1 Cahulaks 73, +1 Balk's Staff 38, +1 Blackmace 11, +1 Phrain's Bow 19, Chameleon Gloves 96, Quicksilver Glove 139 (a psionic power), Storm Ring 46; +1 Draketooth 250 and +3 Dag's Dagger 255 are >= 0xC4, a no-op in DS1's router.
- DS2: +2 El's Drinker 39, +2 Life Stealer 237, +3 Jasmine 168, +2 Magic Weapon 2, +1 Longsword 323, +3 Dagger 327, Cahulaks 180, Quarterstaff 37, +1 Mace 11, Bow 19, +3 Magma blade 317, +2 Rainbow 316, Heartseeker 315 (arrow), +3 Promere hammer 164 (quantity 194), +2 Toothed Club 11, +3 Crystal sword 148, +2 Beast club 132, +2 Staff paralysis 64, Arrow of harm 212, Arrow of binding 189, Gloves 236. DS2 ids 270-329 are the innate band (`spells.MONS` keys).

Open questions: for a bow, which item is the attack item (combat-flow.md: the hand slot's, so the bow's id, not the arrow's); whether stacking items (arrows) keep the id in +0x0F/+0x10 or a count (`0x580:0xDE` copies +0x0F into the charges byte on rows with flag 0x02); ai-type-1 (beneficial) powers fire only with a negative byte +0x14 / +0x16.

## Do
- Extend `WEAPON_EFFECTS` (or read the spell tables directly) to every weapon with an id, melee headers too.
- Settle the open questions above in the exe first.

## Done when
A scenario per game shows a melee weapon's effect on a hit (e.g. DS1 Terror Blade's Poison, DS2 Staff paralysis).
