---
type: task
title: 'Identify items without a store: lore, a spell or a psionic power'
description: 'DS characters have lore 0, so the inventory never auto-identifies; find whether DS1 has an identify spell or psionic power (or a lore-like stat) and wire it to GemRB native identification.'
status: draft
task_state: done
priority: 7
size: M
depends_on: [/tasks/item-identification.md]
touches: [tools/rules.py, tools/spells.py]
tags: [items, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Identify items without a store: lore, a spell or a psionic power

## Goal
The party can identify a found "+N" item in the field, the way BG2 does with lore or the Identify spell.

## Context
- [Item conversion](/conversion/item-conversion.md), "Identification": LoreToID is 25 per plus; IE_LORE is 0 for every DS character (CRE base lore 0, empty `lorebon.2da`), so `InventoryCommon.TryAutoIdentification` never succeeds.
- Check DS1's spell and psionic lists for an identify-like effect (e.g. psionic Object Reading, a preserver divination) and DS1's character stats for anything lore-like. GemRB's native path: find how BG2's Identify spell reaches the GUI's identify window (the shipped GUIScripts and the effect opcode it uses) before adding anything.

## Approach
1. Survey DS1 data for such a spell/power/stat; if none, say so in the Result and propose (to the user) a lorebon/lore table rule, or close this.
2. Wire it natively (lore table, or the spell opening GUIINV's identify path).

## Done when
A party member identifies an item without a store, or the Result explains why DS1 has no such way; scenarios pass.

## Result (2026-12-05)
DS1 has no way to identify an item in the field, so nothing is wired; the task closes on the survey (no code or game data changed).
- **Spells and powers**: none of the DS1 spells or powers in the DS1 spell catalogue (`ref/opends/docs/catalogues/spell-catalogue-ds1.md`, names from SPIN: wizard, cleric/druid, the 34 psionic powers SPIN 139-172 and the stat powers) identifies or reads an object. Its only divination is Detect Invisibility; DS1's psionics have no clairsentience discipline (no Object Reading).
- **Stats**: DS1 characters have STR/DEX/CON/INT/WIS/CHA, the thief skills and PSP; nothing lore-like (CRE lore 0, empty `lorebon.2da`).
- **Dialogue**: of the DS1 GPL strings with "identif", only Kel's "Show me the item, so that I may identify it." (gpl213) is the service, already a store ([identify-service-ds1-stores](/tasks/identify-service-ds1-stores.md)); the rest are guards ("Identify yourselves!", gpl022, gpl135) and backstory (gpl025).
- **Proposed to the user**: an added BG2-style lore rule (party lore from level and INT/WIS through GemRB's native lore tables, so `TryAutoIdentification` works): [party-lore-rule](/tasks/party-lore-rule.md), `proposed`. It departs from DS1, so it waits for the user's promotion.
