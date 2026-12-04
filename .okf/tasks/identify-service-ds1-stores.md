---
type: task
title: 'Which DS1 stores offer identification? (no temple stores yet)'
description: 'Magic items now start unidentified, but no DS1 store offers the Identify service: decide which ones do (all merchants as in BG2, or only temples once temple-services exists) and at what price.'
status: draft
task_state: done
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

## Proposal (2026-12-04)
DS1's eight stores (`work/ds1/src/stores`) and the people around them, checked against DS1's text:
- **Kel (DS107, ST000107, D1RG1A caravan wagon): yes, 500 gold.** A former mage who sells "unique items collected from all over Athas" (`@2192`) under a false name: "I made many enemies during the acquisition of my wares ... I dare not even practice as a mage any longer" (`@2322`); another trader warns "Magic has caused Kel his share of problems" (`@5850`). A black-market magic dealer who knows magic is exactly the fit. Price: BG2's 100 is trivial next to DS item values (a +1 Axe is 18300), and a hunted man charges for the risk; 500 is a port choice, editable in `IDENTIFY`.
- **Algernon the scribe (G2110001): doubtful, filed as needs-user** ([identify-algernon-scribe](/tasks/identify-algernon-scribe.md)). DS1's own item-lore NPC ("My knowledge of magical devices is great -- ask about any item", `@735`), a would-be Veiled Alliance member, but not a merchant: identifying would need a new Identify-only store, and DS1 has him do it for free by dialog.
- **No**: Jark (ST000106, obsidian weapons), Maris (ST000228, a former psionics instructor at Draj, `@3771`: psionics, not magic), Melkor (ST000233, tavern), the Serf (ST000234), the Bowyer, the Armor and Weapon Merchants (ST000283-285). Nothing in DS1 ties them to magic, and magic is outlawed.

## Result (2026-12-04)
`translate/stores.IDENTIFY = {'ds1': {107: 500}}`; `write_sources` passes it to `storesrc.dump`, which writes `id_price` into ST000107.yaml (Stage A). New scenario `kel_identify`: Kel's built store offers Identify at 500 and identifying the unidentified +1 Axe there costs 500 and reveals its name. Jark stays plain (`store_services` still checks his store shows no service row). Doc: [Item conversion](/conversion/item-conversion.md), "Identification". `--all -j4`: 130/131, only arena_opening's dice-dependent "Celgor fights" expect (fails and passes on the same build; filed [arena-opening-celgor-swing-flaky](/tasks/arena-opening-celgor-swing-flaky.md)).

## Question for the user (answered above)
1. Should every DS1 merchant identify (BG2's merchants mostly do), only some (which?), or only temples once [temple-services](/tasks/temple-services.md) adds them?
2. Price per item: BG2 asks 100 gold; DS item values are much larger (a +1 Axe is 18300). 100, or a share of the item's value?

## Approach (after the answer)
Give the chosen stores `id_price` (in `stores.write_sources` / `storesrc.DEFAULTS` if all merchants), update `store_services`' "plain merchant shows no row" step if merchants gain the service, rebuild, run the store scenarios.

## Done when
The chosen DS1 stores show Identify, a scenario identifies an item there, all scenarios pass.
