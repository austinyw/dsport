---
type: architecture
title: "Item conversion"
description: "Planned conversion of Dark Sun items and icons to ITM, keeping DS stats."
status: draft
tags: [items, itm, planned]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4954
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4954
    last_modified: 2026-11-24T05:28:49Z
---

# Item conversion

Next step after the interaction work. Items and their icons are converted first, keeping the DS stats (user instruction). USEWITH handlers are then to become dialogue options on the target creature or object, gated by party inventory with `PartyHasItem`, following the BG2 pattern of gating a reply on holding the item rather than a real use-item-on-target ([Dialog translation](/translation/dialog-translation.md), [Click interaction model](/decisions/click-interaction-model.md)). No conversion is recorded as done yet.
