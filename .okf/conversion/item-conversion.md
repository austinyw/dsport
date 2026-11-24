---
type: architecture
title: "Item conversion"
description: "Planned conversion of Dark Sun items and icons to ITM, keeping DS stats."
status: draft
tags: [items, itm, planned]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4954
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4954
    last_modified: 2026-11-24T05:28:49Z
---

# Item conversion

Next step after the interaction work. Items and their icons are converted first, keeping the DS stats (user instruction, 2026-11-24). USEWITH handlers are then to become dialogue options on the target creature or object, gated by party inventory with `PartyHasItem`, following the BG2 pattern of gating a reply on holding the item rather than a real use-item-on-target ([Dialog translation](/translation/dialog-translation.md), [Click interaction model](/decisions/click-interaction-model.md)). No conversion is done yet.

## Design (session 6 survey)
- Source: 755 item records (`item_records.json`; scenery such as doors and chests too) over 115 IT1R base types ([Dark Sun data formats](/reference/dark-sun-data-formats.md), Items).
- ITM per record `DI<rdff 5 digits>`; icon = the base object's world sprite (frame 0, 8-16 px) upscaled 2x nearest into 32x32, one BAM per sprite id. The demo inventory slots are 36-42 px and its icons 32 px.
- DS armour comes in chest, arm and leg pieces plus boots: arms → gloves slot, a new LEGS slot (itemtype/slottype rows, a runtime button).
- GPL item ops: GIVE → GiveItemCreate/GiveItem, TAKE → DestroyPartyItem/TakePartyItem*, SEARCH → PartyHasItem, DROP-all → DropInventory.

## Tasks
[Convert DS items to ITM with icons](/tasks/item-itm-conversion.md) → [Creature inventories](/tasks/creature-inventories.md), [GIVE/TAKE/SEARCH/DROP](/tasks/item-script-actions.md) → [USEWITH replies](/tasks/usewith-dialogue-replies.md), [PICKUP triggers](/tasks/pickup-triggers.md), [Merchants as STO stores](/tasks/shops-to-sto.md).
