---
type: task
title: 'Items start unidentified; identify them at temples and shops (BG2 identify screen)'
description: 'In DS every item comes identified. Make magic items start unidentified, behaving as GemRB treats unidentified items natively (as BG2), with identification sold at temples (BG2 identify screen).'
status: draft
task_state: done
priority: 5
size: L
depends_on: [/tasks/store-service-screens.md]
touches: [tools/items.py, tools/ie/formats.py, tools/plain/storesrc.py, gemrb/GUIScripts/darksun/DSStore.py, tests/scenarios/item_identify.json]
tags: [items, rules, ui]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T08:00:00Z
---

# Items start unidentified; identify them at temples and shops (BG2 identify screen)

## Goal
Magic items are found unidentified and can be identified for money (`bg2identify.PNG`, offered at temples), in Dark Sun look.

Result (2026-12-03): GemRB 0.9.5 behaves as BG2 (checked in the ship source): an unidentified item keeps its full equip bonuses and only hides name and description; LoreToID 0 items are identified on creation. `tools/items.py` gives every +N item LoreToID 25/plus with its base name and text; creature items drop unidentified; `DSStore` has an identify view; STO YAML `id_price` adds the service. No DS1 store offers it yet and party lore is 0 (follow-ups identify-service-ds1-stores, needs-user, and party-identify-lore-spell). Scenario `item_identify`; details in [Item conversion](/conversion/item-conversion.md).

## Context
- User instruction (2026-12-02) and the BG2 reference shots in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, gitignored): [BG2-style shops](/ideas/bg2-style-shops.md). "These all should be used in the port, and should be useable like BG2 with the visual font of Dark Sun."
- The user: "All items come stock identified in Dark Sun, which really doesn't make sense. In GemRB games, you can usually use unidentified items as their base items with none of the actual bonuses until you identify them."
- **Decided (user, 2026-12-02):** if BG2 gives an unidentified item its full bonuses when equipped and hides only the name and description, "then follow that behavior." So: confirm what GemRB 0.9.5 does (Claude's memory of BG2, not verified) and use the native behaviour; build no custom "no bonuses until identified" rule. Only if GemRB turns out to behave otherwise, report what it does in the summary and still follow the native behaviour.
- Also to settle from the data: which DS items count as magical, their lore values, and how the party identifies without a temple (lore, a spell or psionic power).

## Approach
1. Read how GemRB 0.9.5 treats the identified flag (equip effects, use of charges, name and description, lore check).
2. `tools/items.py`: unidentified name and description, lore, the flag off for magic items; items in starting equipment stay identified.
3. Identify screen in `DSStore` and an identify price in temple STOs ([temple-services](/tasks/temple-services.md)).
4. Scenario: an unidentified item shows its base name, is identified at a temple, then shows its real name.

## Done when
Magic items start unidentified, can be identified for money, an unidentified item behaves as GemRB does natively (checked and written down), scenarios pass.
