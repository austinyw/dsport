---
type: task
title: 'Party lore rule: identify items in the field the BG2 way'
description: 'DS1 has no identify spell, power or lore stat; add a BG2-style lore value (level and INT/WIS through GemRB native lore tables) so InventoryCommon.TryAutoIdentification can identify +N items, if the user wants this departure from DS1.'
status: draft
task_state: done
priority: 7
size: M
parent: party-identify-lore-spell
depends_on: [/tasks/party-identify-lore-spell.md]
touches: [tools/rules.py, tools/pregens.py, gemrb/GUIScripts/darksun/DSCharGenRules.py]
verify: [party_lore_identify]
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

## Result (2026-12-06)
Added BG2-style party lore via GemRB's native tables so `InventoryCommon.TryAutoIdentification` identifies "+N" items in the field:
- `tools/rules.py`: writes `LORE.2DA` (`RATE` per level: preserver/thief/psionicist 3, fighter/gladiator/cleric/druid/ranger 1, read by `LUCommon.SetupLore`) and `LOREBON.2DA` (BG2 INT/WIS bonus for scores 0..25, overriding the demo's empty stub and applied twice in `Actor::RefreshPCStats`).
- `tools/pregens.py`: computes each pregen's starting base lore from `LORE.2DA` (matching `LUCommon.SetupLore`) and writes CRE V1.0 byte `0x66` (`DSBASE.CRE` keeps 0).
- `gemrb/GUIScripts/darksun/DSCharGenRules.py`: calls `LUCommon.SetupLore(slot)` in `FinalizePC` for custom-created characters.
- Verified by `party_lore_identify` (proven: FAIL on main's game, PASS on this build) and DS1 suite 137/137. Recorded the GemRB 0.9.5 lore mechanics in `.okf/engine/gemrb-facts.md`, updated `.okf/conversion/item-conversion.md`, and logged the deliberate departure in `.okf/decisions/ds-vs-gemrb.md`.
