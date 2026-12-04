---
type: task
title: 'Which DS1 stores offer identification? (no temple stores yet)'
description: 'Magic items now start unidentified, but no DS1 store offers the Identify service: decide which ones do (all merchants as in BG2, or only temples once temple-services exists) and at what price.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/item-identification.md]
touches: [tools/stores.py, tools/plain/storesrc.py]
tags: [items, rules, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Which DS1 stores offer identification? (no temple stores yet)

## Goal
The party can identify the "+N" items it finds somewhere in DS1 for money.

## Context
- [Item conversion](/conversion/item-conversion.md), "Identification": items with a DS bonus start unidentified (base name, base text, full bonuses when equipped, as GemRB/BG2). The party has no lore, so only a store's Identify service reveals them. `plain/storesrc.py` takes `id_price: N` per store YAML (> 0 adds the service); `DSStore` has the identify view (scenario `item_identify`).
- The task asked for identification "at temples", but DS1 has no temple stores: [temple-services](/tasks/temple-services.md) is still open. Until a store offers it, items stay unidentified forever (harmless: their bonuses apply).

## User answer (2026-12-03)
Only where it fits the setting. Dark Sun has no temples, its druids are ornery, and magic is technically outlawed, so identification is not a plain shop service. Look through DS1's places and people for ones where it makes sense (a sage or scholar, a black-market or smuggler dealer in magic, a preserver contact, a templar who confiscates magic, ...), propose the list with the reason for each (place, NPC, store id, what DS1 itself says about them) and the price, and implement it for the ones the proposal is sure about. Ask the user (`needs-user` follow-up) only about the doubtful ones. Not every merchant, and not "temples".

## Question for the user (answered above)
1. Should every DS1 merchant identify (BG2's merchants mostly do), only some (which?), or only temples once [temple-services](/tasks/temple-services.md) adds them?
2. Price per item: BG2 asks 100 gold; DS item values are much larger (a +1 Axe is 18300). 100, or a share of the item's value?

## Approach (after the answer)
Give the chosen stores `id_price` (in `stores.write_sources` / `storesrc.DEFAULTS` if all merchants), update `store_services`' "plain merchant shows no row" step if merchants gain the service, rebuild, run the store scenarios.

## Done when
The chosen DS1 stores show Identify, a scenario identifies an item there, all scenarios pass.
