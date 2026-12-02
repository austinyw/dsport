---
type: task
title: 'Items start unidentified; identify them at temples and shops (BG2 identify screen)'
description: 'In DS every item comes identified. Make magic items start unidentified, usable as their base item without the magic until identified, with identification sold at temples (BG2 identify screen).'
status: draft
task_state: open
priority: 5
size: L
depends_on: [/tasks/store-service-screens.md]
touches: [tools/items.py, gemrb/GUIScripts/darksun/DSStore.py, tools/storeui.py, tests/scenarios/item_identify.json]
tags: [items, rules, ui]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T08:00:00Z
---

# Items start unidentified; identify them at temples and shops (BG2 identify screen)

## Goal
Magic items are found unidentified and can be identified for money (`bg2identify.PNG`, offered at temples), in Dark Sun look.

## Context
- User instruction (2026-12-02) and the BG2 reference shots in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, gitignored): [BG2-style shops](/ideas/bg2-style-shops.md). "These all should be used in the port, and should be useable like BG2 with the visual font of Dark Sun."
- The user: "All items come stock identified in Dark Sun, which really doesn't make sense. In GemRB games, you can usually use unidentified items as their base items with none of the actual bonuses until you identify them."
- **Check first (Claude's doubt, not verified):** in BG2 an unidentified item, as far as Claude remembers, already gives its full bonuses when equipped; only its name and description are hidden. If GemRB 0.9.5 does the same, "no bonuses until identified" is not native. Then put the choice to the user as a `needs-user` task: BG2's native behaviour, or a custom rule (e.g. the item's effects gated on the identified flag).
- Also to settle from the data: which DS items count as magical, their lore values, and how the party identifies without a temple (lore, a spell or psionic power).

## Approach
1. Read how GemRB 0.9.5 treats the identified flag (equip effects, use of charges, name and description, lore check).
2. `tools/items.py`: unidentified name and description, lore, the flag off for magic items; items in starting equipment stay identified.
3. Identify screen in `DSStore` and an identify price in temple STOs ([temple-services](/tasks/temple-services.md)).
4. Scenario: an unidentified item shows its base name, is identified at a temple, then shows its real name.

## Done when
Magic items start unidentified, can be identified for money, the base-item question is answered (built or with the user), scenarios pass.
