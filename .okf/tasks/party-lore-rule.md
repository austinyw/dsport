---
type: task
title: 'Party lore rule: identify items in the field the BG2 way'
description: 'DS1 has no identify spell, power or lore stat; add a BG2-style lore value (level and INT/WIS through GemRB native lore tables) so InventoryCommon.TryAutoIdentification can identify +N items, if the user wants this departure from DS1.'
status: draft
task_state: proposed
priority: 7
size: M
parent: party-identify-lore-spell
depends_on: [/tasks/party-identify-lore-spell.md]
touches: [tools/rules.py]
tags: [items, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Party lore rule: identify items in the field the BG2 way

## Goal
A party member with enough lore identifies a "+N" item (LoreToID 25 per plus) from the inventory, as in BG2.

## Context
- [party-identify-lore-spell](/tasks/party-identify-lore-spell.md) found no DS1 spell, psionic power, stat or dialogue that identifies in the field; only Kel and Algernon do (stores). This rule is a departure from DS1: the user decides whether to add it (record it in [Where the port departs from Dark Sun](/decisions/ds-vs-gemrb.md)).
- [Item conversion](/conversion/item-conversion.md), "Identification": CRE lore 0, `lorebon.2da` an empty stub.
- First check (gemrb-facts, then GemRB source) how 0.9.5 computes IE_LORE for a BG2-style game: whether it reads a per-class `lore.2da` on level-up and `lorebon.2da` (INT/WIS) at runtime, or only the CRE's stored value.

## Questions for the user
- Add a lore rule at all? If so, who gets lore (all classes as BG2's `lore.2da`, or only preservers/psionicists/bards-equivalent) and how fast?

## Done when
A scenario shows a party member auto-identifying a +1 item from the inventory; scenarios pass.
