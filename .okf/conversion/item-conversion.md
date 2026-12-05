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

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/data/ie-file-formats.md`, `D:/Downloads/gemrb/gemrb/.okf/subsystems/effects-and-opcodes.md`; doc `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/Tables/itemtype.txt`, `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/Tables/slottype.txt`, `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/Engine/Usability.txt`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/plugins/ITMImporter/` ([map](/engine/index.md#gemrb-side-map)).

Items and their icons are converted keeping the DS stats (user instruction, 2026-11-24). USEWITH handlers are then to become dialogue options on the target creature or object, gated by party inventory with `PartyHasItem`, following the BG2 pattern of gating a reply on holding the item rather than a real use-item-on-target ([Dialog translation](/translation/dialog-translation.md), [Click interaction model](/decisions/click-interaction-model.md)).

## What the build does (`tools/items.py`, called by `build_game.py`)
- Source: 755 item records (`item_records.json`) over 115 IT1R base types ([Dark Sun data formats](/reference/dark-sun-data-formats.md), Items). IT1R is parsed directly (u16 weight).
- **Scenery skipped**: IT1R placement 0 and weight >= 30 lb (doors, chests, curtains, floor safes, eye stalks, the ragged man): 478 records. 277 records become `DI<rdff 5 digits>.ITM`.
- **Icons**: the item's OJFF `bmp_id` world sprite, frame 0, default palette, index 0 transparent, scaled by the largest whole factor up to 4 that fits 32x32 (sprites are 7-16 px; a fixed 2x left them tiny), centred. One BAM per sprite id, `DIB<bmp>` (208), one cycle with the icon twice (GemRB reads icons with `GetAnySprite(icon, -1, frame)`, frames 0 and 1). Used as inventory, ground and description icon.
- **Item type**: shield bit -> SHIELD; ammo -> ARROW/BOLT/BULLET by name; missile weapon -> DART if thrown (chatkcha), else SLING/XBOW/BOW by name; placement chest/waist/arms/feet/head/neck/cloak/finger/legs -> ARMOR/BELT/BRACER/BOOT/HELMET/AMULET/CLOAK/RING/LEGS; hand weapons by name fragment (`WEAPON_NAMES`), else MACE (blunt) or SMSWORD; wands, scrolls, bag; else MISC.
- **Stats**: weight = tenths/10 rounded; price = DS value (9999/65000 -> 0 and the critical-item flag); two-handed flag from IT1R 0x40; magical flag for special class 6 or a bonus; enchantment = instance bonus. Weapons get one extended header (melee type 1 with the add-strength flag; launcher type 4; ammo and self-contained missile weapons type 2), dice/sides from IT1R, THAC0 and damage bonus = IT1R mod + instance bonus, damage type from the DS bits (blunt 2, slash 3, pierce 1, combinations 6/7/8). A melee weapon with the thrown bit (Dag's Dagger) gets a second, ranged header. Armour and shields get an equipped opcode 0 (AC bonus) of base AC + bonus.
- **Wizard scrolls** (DS1, [ds1-scroll-learning-int](/tasks/ds1-scroll-learning-int.md)): IT1R row 96, type SCROLL; the record's `quantity` is the DS1 spell id. When `spells.SPELLS` has that spell, the scroll gets a cast header (opcode 146, or 148 for an area spell; 1 charge, vanishes) and a learn header whose first effect is opcode 147 (GemRB's "Read"). Rule and INTMOD: [Character rules](/gameplay/character-rules.md).
- Names and a generated description (damage, attacks, range, two-handed, AC bonus, weight, cannot be sold) go to the TLK. Usability is left open (DS classes are not IE classes); `dsitems.2da` keeps IT1R row, DS legal-class mask, special class and original value for later class rules.
- **DS2** (`build_ds2.py`, 2026-12-03): DS2 has no IT1R. `items.base_types(game)` reads OBJEX.GFF `'ALL '` id 4 (102 rows x 15 bytes, the IT1R fields without the never-read ones, layout in ref/opends `object-formats.md` 4.3) into `DS2BaseType`; `dump_records.py` parses the 23-byte DS2 item record (`parse_ds2_item_records`: names from RESOURCE.GFF TEXT 1000, 1-based lines; no instance bonus). DS2 weights are mostly 0, so scenery is placement 0 with material bit 0x20 (door, bed, cabinet, shutters) or an unbreakable container (flag 0x08, breakage 255: chest). 1,233 records -> 522 ITMs, 435 icons; records without an OJFF (703 Darts) get no icon. Only 4 DS2 objects have PICKUP handlers.

## LEGS slot
GemRB reads a fixed 38 item slots from a V1.0 CRE, so a slottype row cannot be appended. Row 14 of `slottype.2da` (the 4th quiver slot, which has no button in the demo window) becomes LEGS: type 65536 (bit 16; bit 15 is GemRB's `SLOT_INVENTORY`), control 120, effect 1. `itemtype.2da` gets a dummy INVENTORY column and a LEGS column, and a LEGS row (type 39). The darksun `GUIINV.py` creates button 120 at the bottom centre of the paperdoll frame (the window has no free space beside the other slots). Quiver slots stay contiguous (rows 11-13), so GemRB's ranged-slot range is intact.

## Found on the way
- The demo `effects.ids` maps only two opcodes, so no item effect worked: the port ships GemRB's `unhardcoded/bg2/effects.ids` in `gemrb/override` ([GemRB practicalities](/engine/gemrb-practicalities.md)).
- Our `GameCheck.py` never loaded (see [GemRB custom GameType](/engine/gemrb-custom-gametype.md)); with it, the inventory uses the demo paperdoll path (`IsGemRBDemo`).
- The AC stat (`IE_ARMORCLASS`) shows the total after equip effects (base 10, leg armour -> 9).

## Items on the ground and PICKUP handlers (2026-11-26)
- Items whose region MAS registers a PICKUP handler (`rgn2area.pickup_ids`, 7 objects in DS1) become ARE ground piles `PK<oid>_<k>`, one per placement (`rgn2area.add_piles`; container type 4, no vertices, bounding box = the DS sprite box, position = its centre, which is where GemRB draws the ground icon). Their sprites are left out of the background. All other world items are still baked into the background.
- Piles are native: the party picks them up with GemRB's own pile UI. A pile's container script is ignored by GemRB (`AREImporter::GetContainer` resets it for piles), so the area script detects the pickup: `!Contains("DI<oid>","PK<oid>_<k>")` fires once per pile (global `PK<oid>_<k>`), sets `PK<oid>` = 1, and the handler (guard `TP<oid>` = n, `PK<oid>` = 1) clears it. An item that is not on the map (a script gives it) fires when the party first has it (`PartyHasItem`, state in `PH<oid>`). A pickup while no handler is registered is dropped (`bafbuild.pickup_detectors`).
- Harness: `GemRB.ChangeContainerItem(1, slot, 1)` takes from the pile at Player1's feet (`TileMap::GetContainer` tests the pile's bounding box), so a scenario jumps onto the pile first.
- Known gap: handlers that act on the item as an object (Elder's Bowl 1309: `ActionOverride("DS1309",...)`, REQUEST 9 replace) find no actor now that it is a pile.

## Merchants as STO stores (shops-to-sto)
- A DS merchant is an object that `SHOP(obj)` opens; its trade screen lists that object's own items, given beforehand by `GIVE(n, item, merchant, 9999)` (often a random stocking loop, GPL 71/185). The port writes one STO per merchant, `ST<oid:06d>` (`tools/translate/stores.py`).
- Merchants and stock are found statically before translation (`stores.scan`): `SHOP(name(-id))` anywhere marks a merchant and `GIVE(..., name(-id), NEW)` anywhere is its stock; `SHOP(gname[6|7])` (the object running the code) reached from an object's talk entry marks that object, with the GIVEs reached from the same entry. A random loop's GIVE sites each count once, so the stock is the union of what the loop can draw. `stores.add_carried` adds each merchant's RDFF pack: most merchants (Jark, Kel, Maris, the Weapon Merchant) are stocked only that way. The GIVEs still run (the CRE gets the items); the STO is what the party trades with.
- `SHOP(merchant)` becomes `StartStore("ST<oid>",LastTalkedToBy(Myself))` (`stores.shop_action`). In a dialog (`dlgbuild`) the store opens when the dialog ends, as in BG2 store dialogs, so the DS lines after SHOP (a remark on what was bought) are dropped. A SHOP of a computed object or of an object without a store is noted in the todo report and skipped.
- Stage A writes `<src>/stores/<STO>.yaml` (`stores.write_sources` -> `plain/storesrc.dump`: name, merchant id, title `@id`, `sell_markup` 100, `buy_markup` 50, `buys` = all 40 `itemtype.2da` rows, stock `[resref, amount]`); Stage B compiles them to STO (`storesrc.compile_dir`). Prices are the ITM prices; the markups are a port choice (DS1's trade rules are not decoded) and stay editable in the YAML.
- Verified by scenarios `merchant_store` and `store_window`.

## Identification (item-identification, 2026-12-03)
- **GemRB 0.9.5's native behaviour (read in `gemrb-wt/ship`)**: an item with `LoreToID` 0 is identified whenever it is created or loaded (`Interface::SanitizeItem`, from `ReadItem` for CRE/ARE/STO items and from `CreateItemCore`); anything else keeps the slot's flag. Unidentified shows the ITM's unidentified name (0x08) and description (0x50). **Equip effects ignore the flag** (as BG2: an unidentified magic weapon or armour gives its full bonuses); only an ability header with `IDReq` set needs identification (`Inventory.cpp` header list, `GUIScript` CanUseItem). GUIScripts identify through `InventoryCommon.TryAutoIdentification` (party lore >= `LoreToID`) and stores through `ChangeStoreItem(pc, slot, SHOP_ID)`, which sets the flag but leaves the slot's `SELECTED` mark (unmark first).
- **The port**: `tools/items.py` gives every item with a DS bonus (> 0, the "+N" items: the only property our ITMs add to the base item) `LoreToID` = 25 per plus (max 100), the base item's name (`base_name`) and description (bonus 0) as its unidentified text. Bonus-0 items, including DS's `special` 6 "magic" ones (Pot of Water, Ring of Insight: no converted magic property to hide), stay identified. `make_cre` writes creature items with flags 0, so a magic item a monster or NPC carries drops unidentified; containers already wrote 0. Pregens carry nothing.
- **Party lore is 0**: DS has no lore; CRE base lore is 0 and the override's `lorebon.2da` is an empty stub, so `TryAutoIdentification` never succeeds. Only a store's Identify service identifies today. DS1 has no identify spell, psionic power or lore-like stat either ([party-identify-lore-spell](/tasks/party-identify-lore-spell.md), 2026-12-05); a BG2-style lore rule is [party-lore-rule](/tasks/party-lore-rule.md) (proposed).
- **Identify service**: `plain/storesrc.py` YAML key `id_price` (> 0 adds `STO_ID`); `translate/stores.IDENTIFY` sets it per DS merchant (identify-service-ds1-stores, 2026-12-04): in DS1 only Kel (ST000107, 500 gold), the former mage selling magic items under a false name; Athas has no temples and magic is outlawed, so plain merchants do not identify (scenario `kel_identify`). Algernon the scribe (DS78, D1RG07, not a merchant) identifies at 200 gold (user, twice BG2; [identify-algernon-scribe](/tasks/identify-algernon-scribe.md)): `translate/stores.SCRIBES` gives him an empty store ST000078 (`storesrc` key `identify_only`: STO flags identify only, buys nothing), and `stores.scribe_replies` (called at the end of `DialogBuilder.build`) adds the reply "Can you identify some of our items?" to each G2110001 state saying his item menu (@742), ending the dialog on `StartStore`. GemRB keeps Buy & Sell as a plain store's mandatory first service, so `DSStore.Services` drops it when the store's flags allow neither buying nor selling (scenario `algernon_identify`). `DSStore`'s identify view reuses the backpack list, Sell button ("Identify") and its total label; the left pane shows the identified names and descriptions. Scenario `item_identify`.

## Verified by
Scenario `items_inventory`: CreateItem of a long sword, chain chest armour, arrows and a chatkcha; chain leg armour created into the LEGS slot (`HasItemEquiped`), AC below 10, inventory screenshot with the icons.

## Tasks
[Convert DS items to ITM with icons](/tasks/item-itm-conversion.md) (done) -> [Creature inventories](/tasks/creature-inventories.md), [GIVE/TAKE/SEARCH/DROP](/tasks/item-script-actions.md) -> [USEWITH replies](/tasks/usewith-dialogue-replies.md), [PICKUP triggers](/tasks/pickup-triggers.md), [Merchants as STO stores](/tasks/shops-to-sto.md).
