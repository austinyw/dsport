---
type: task
title: 'Algernon the scribe identifies items (Identify-only store, 200 gold)'
description: 'DS1 lets the scribe Algernon (G2110001) tell the party about its magic items by dialog. User decision: give him an Identify-only store at 200 gold per item (twice BG2), opened from his "ask about any item" answer.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/identify-service-ds1-stores.md]
touches: [tools/translate/stores.py, tools/plain/storesrc.py]
tags: [items, rules, ui]
verify: [algernon_identify]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Algernon the scribe identifies items

## Goal
DS1's own item-lore NPC also identifies the party's unidentified items, for 200 gold each.

Result (2026-12-04): his item menu (@742) has the reply "Can you identify some of our items?", which opens the identify-only ST000078 (200 gold; DSStore drops Buy & Sell); scenario `algernon_identify` passes, suite 134/134.

## Context
- [identify-service-ds1-stores](/tasks/identify-service-ds1-stores.md) gave the Identify service only to Kel (ST000107, 500 gold): the former mage who sells magic items under a false name.
- Algernon (dialog G2110001, also reached from S211067A / S2112F30) is DS1's own identifier: "I am a scribe. My knowledge of magical devices is great -- ask about any item and I will elucidate" (`@735`), then per category "What kind of magic item do you want to know about?" (`@742`..`@775`). He wants to join the Veiled Alliance (`@731`, `@741`), so he is a preserver ally. He is not a merchant (no SHOP), so he has no STO.
- In the port, his dialog only tells; it does not set the items' identified flag. Ways to fit him in: (a) give him an Identify-only STO (a `stores.IDENTIFY`-like entry plus a new merchant entry, store flags identify only, no buy/sell) opened from his "ask about any item" answer; (b) leave him as DS1 has him (lore text only).

## Answer (user, 2026-12-04)
(a): Algernon identifies, at twice the price of BG2 shops. BG2 asks 100 gold per item, so his price is **200 gold** (`IDENTIFY` entry for his new merchant entry).

## Questions for the user (answered above)
1. Should Algernon identify (a) or stay lore-only (b)?
2. If (a): price? DS1 lets him do it for free; he is an ally hoping to join the Alliance, so 0-100 gold fits better than Kel's 500.

## Done when
His "ask about any item" answer opens an Identify-only store at 200 gold per item, a scenario identifies an item there, all scenarios pass.
