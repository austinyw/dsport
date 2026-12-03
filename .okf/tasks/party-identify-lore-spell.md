---
type: task
title: 'Identify items without a store: lore, a spell or a psionic power'
description: 'DS characters have lore 0, so the inventory never auto-identifies; find whether DS1 has an identify spell or psionic power (or a lore-like stat) and wire it to GemRB native identification.'
status: draft
task_state: open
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
