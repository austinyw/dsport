---
type: architecture
title: "Item conversion"
description: "How Dark Sun items and icons become ITM/BAM files keeping the DS stats (tools/items.py), and the LEGS slot."
status: draft
tags: [items, itm, bam, conversion]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T12:00:00Z
sources:
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4954
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4954
    last_modified: 2026-11-24T05:28:49Z
  - id: items-py
    resource: file:tools/items.py
    title: "Item converter (session 7)"
---

# Item conversion

Items and their icons are converted keeping the DS stats (user instruction, 2026-11-24). USEWITH handlers are then to become dialogue options on the target creature or object, gated by party inventory with `PartyHasItem`, following the BG2 pattern of gating a reply on holding the item rather than a real use-item-on-target ([Dialog translation](/translation/dialog-translation.md), [Click interaction model](/decisions/click-interaction-model.md)).

## What the build does (`tools/items.py`, called by `build_game.py`)
- Source: 755 item records (`item_records.json`) over 115 IT1R base types ([Dark Sun data formats](/reference/dark-sun-data-formats.md), Items). IT1R is parsed directly (u16 weight).
- **Scenery skipped**: IT1R placement 0 and weight >= 30 lb (doors, chests, curtains, floor safes, eye stalks, the ragged man): 478 records. 277 records become `DI<rdff 5 digits>.ITM`.
- **Icons**: the item's OJFF `bmp_id` world sprite, frame 0, default palette, index 0 transparent, scaled by the largest whole factor up to 4 that fits 32x32 (sprites are 7-16 px; a fixed 2x left them tiny), centred. One BAM per sprite id, `DIB<bmp>` (208), one cycle with the icon twice (GemRB reads icons with `GetAnySprite(icon, -1, frame)`, frames 0 and 1). Used as inventory, ground and description icon.
- **Item type**: shield bit -> SHIELD; ammo -> ARROW/BOLT/BULLET by name; missile weapon -> DART if thrown (chatkcha), else SLING/XBOW/BOW by name; placement chest/waist/arms/feet/head/neck/cloak/finger/legs -> ARMOR/BELT/BRACER/BOOT/HELMET/AMULET/CLOAK/RING/LEGS; hand weapons by name fragment (`WEAPON_NAMES`), else MACE (blunt) or SMSWORD; wands, scrolls, bag; else MISC.
- **Stats**: weight = tenths/10 rounded; price = DS value (9999/65000 -> 0 and the critical-item flag); two-handed flag from IT1R 0x40; magical flag for special class 6 or a bonus; enchantment = instance bonus. Weapons get one extended header (melee type 1 with the add-strength flag; launcher type 4; ammo and self-contained missile weapons type 2), dice/sides from IT1R, THAC0 and damage bonus = IT1R mod + instance bonus, damage type from the DS bits (blunt 2, slash 3, pierce 1, combinations 6/7/8). A melee weapon with the thrown bit (Dag's Dagger) gets a second, ranged header. Armour and shields get an equipped opcode 0 (AC bonus) of base AC + bonus.
- Names and a generated description (damage, attacks, range, two-handed, AC bonus, weight, cannot be sold) go to the TLK. Usability is left open (DS classes are not IE classes); `dsitems.2da` keeps IT1R row, DS legal-class mask, special class and original value for later class rules.

## LEGS slot
GemRB reads a fixed 38 item slots from a V1.0 CRE, so a slottype row cannot be appended. Row 14 of `slottype.2da` (the 4th quiver slot, which has no button in the demo window) becomes LEGS: type 65536 (bit 16; bit 15 is GemRB's `SLOT_INVENTORY`), control 120, effect 1. `itemtype.2da` gets a dummy INVENTORY column and a LEGS column, and a LEGS row (type 39). The darksun `GUIINV.py` creates button 120 at the bottom centre of the paperdoll frame (the window has no free space beside the other slots). Quiver slots stay contiguous (rows 11-13), so GemRB's ranged-slot range is intact.

## Found on the way
- The demo `effects.ids` maps only two opcodes, so no item effect worked: the port ships GemRB's `unhardcoded/bg2/effects.ids` in `gemrb/override` ([GemRB practicalities](/engine/gemrb-practicalities.md)).
- Our `GameCheck.py` never loaded (see [GemRB custom GameType](/engine/gemrb-custom-gametype.md)); with it, the inventory uses the demo paperdoll path (`IsGemRBDemo`).
- The AC stat (`IE_ARMORCLASS`) shows the total after equip effects (base 10, leg armour -> 9).

## Verified by
Scenario `items_inventory`: CreateItem of a long sword, chain chest armour, arrows and a chatkcha; chain leg armour created into the LEGS slot (`HasItemEquiped`), AC below 10, inventory screenshot with the icons.

## Tasks
[Convert DS items to ITM with icons](/tasks/item-itm-conversion.md) (done) -> [Creature inventories](/tasks/creature-inventories.md), [GIVE/TAKE/SEARCH/DROP](/tasks/item-script-actions.md) -> [USEWITH replies](/tasks/usewith-dialogue-replies.md), [PICKUP triggers](/tasks/pickup-triggers.md), [Merchants as STO stores](/tasks/shops-to-sto.md).
