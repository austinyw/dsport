---
type: task
title: 'Convert DS items to ITM with icons'
description: 'Every DS1 item record becomes an ITM with its Dark Sun stats and a 2x-upscaled sprite icon; add a LEGS slot.'
status: draft
task_state: done
priority: 1
size: L
depends_on: []
touches: [tools/items.py (new), tools/build_game.py, gemrb/override/effects.ids, gemrb/GUIScripts/darksun/Game.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/items_inventory.json, gemrb/override/itemtype.2da, gemrb/override/slottype.2da, gemrb/GUIScripts/darksun/GUIINV.py]
tags: [items, itm, bam, conversion]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
  - id: session-6
    resource: session:24741933-6db6-4803-9c9f-581007d2c142
    title: 'Session 6 item survey'
---

# Convert DS items to ITM with icons

## Goal
Result (session 7): done. 277 ITMs + 208 icon BAMs (478 scenery records skipped), LEGS slot = slottype row 14, `items_inventory` scenario passes; details in [Item conversion](/conversion/item-conversion.md).

Write `DI<rdff 5 digits>.ITM` for every item record (`extract/ds1/records/item_records.json`, 755 records incl. scenery) and an inventory icon BAM, keeping DS stats (user decision: [Item conversion](/conversion/item-conversion.md)).

## Context
Data layout: [Dark Sun data formats](/reference/dark-sun-data-formats.md) (Items). ITM v1 offsets: `ref/iesdp/_data/file_formats/itm_v1/*.yml`; samples `demo/override/fist.itm`, `ruby.itm`. Slot tables: [GemRB reference](/reference/gemrb-reference.md) (Items, CRE).

## Approach
- Usability bits: classes/races carry BG2 bits but thri-kreen and the new class combos (IDs 23+) have none; see [Character rules](/gameplay/character-rules.md).
- Parse IT1R yourself (u16 weight at +4; the vendored parser reads one byte).
- Icon: base OJFF `bmp_id` sprite frame 0 (`dsimg.decode`, default palette, index 0 transparent), nearest 2x, fit 32x32; one BAM per bmp id (`DIB<bmp>`); description icon = same BAM.
- Item type by placement: chest → ARMOR(2), arms → BRACER(6, gloves slot), legs → new LEGS row, feet → BOOT(4), head → HELMET(7), neck → AMULET(1), finger → RING(10), waist → BELT(3), cloak → CLOAK(32), shield bit → SHIELD(12), ammo → ARROW(5), missile weapon → BOW(15)/SLING(18)/DART(24, thrown chatkcha), hand weapons by name (dagger 16, mace/club 17, sword 19/20, axe 25, staff 26, spear 29, polearm 30), else MISC(0); wands 35.
- LEGS slot: add an `itemtype.2da` column (bit 15) and row (type 39), and a `slottype.2da` row appended at the end (keeps CRE word order; effect 1); create its button in a darksun `GUIINV.py` with `Window.CreateButton` under the paperdoll (~(384,252), 36x36).
- Stats: weight = tenths/10, price = value (9999/65000 → 0 + critical flag), enchantment = instance bonus; armour AC → opcode 0 equipped effect (base_AC + bonus); weapons: one ability (melee: type 1, range 1; launcher: type 4; ammo/thrown: type 2), dice/sides, THAC0 and damage bonus = IT1R mod + bonus, damage type from DS bits (8 crushing, 0x10 slashing, 0x20 piercing, combos → 6/7/8), add-strength flag on melee/thrown.
- Names and a description (damage, AC, weight, range, usable by) into the TLK; keep `legal_class` in a `dsitems.2da` sidecar for later class rules.

## Done when
The build writes the ITMs/BAMs; a scenario gives an item (`start.items`) and screenshots the inventory with the icon visible; all scenarios pass.

## Depends on
- Nothing: this task can start now.
