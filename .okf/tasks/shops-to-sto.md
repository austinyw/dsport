---
type: task
title: 'Merchants as STO stores'
description: 'Turn DS merchants (SHOP) into IE stores: STO files with their stock, StartStore in their dialogs.'
status: draft
task_state: done
priority: 2
size: L
depends_on: [/tasks/item-itm-conversion.md]
touches: [tools/translate/dlgbuild.py, tools/translate/stores.py, tools/translate/actions.py, tools/translate/driver.py, tools/plain/storesrc.py, tools/build_game.py, tools/ie/formats.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/merchant_store.json]
tags: [items, shops, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Merchants as STO stores

## Goal
Result (2026-11-27): done. 8 merchants (106 Jark, 107 Kel, 228 Maris, 233 Melkor, 234 Serf, 283-285 GPL 185's vendors) get `ST<oid>.STO` (`tools/translate/stores.py`, sources `<src>/stores/*.yaml`, `tools/plain/storesrc.py`). Stock = the merchant's RDFF pack + every GIVE(n, item, merchant, NEW) its scripts can reach (GPL 185 writes GIVE with item and receiver swapped). SHOP ends the dialog on `StartStore`. Scenario `merchant_store` buys from Jark through the store API (harness steps `store`, `buy`); 35/35 scenarios pass (two timing flakes passed on rerun). Left open: Serf's shop sits behind `RANGE(party, 234) > 5`, which the translator assumes true, so his dialog never reaches SHOP; Melkor's GPL 71 empties his pack (TAKE all) before restocking, but the STO still lists the pack too.

DS merchants open a store. The store window (BG2 layout) is its own task: [Store window](/tasks/store-window.md).

## Approach
Detect SHOP (op 0x24); write STO files with the merchant stock; `StartStore`. G2110001 (named here first, 1,274 stale reads) is not a merchant: GPL 211-213 is an item-lore sage, so its stale reads are a separate issue.

## Done when
A scenario opens a merchant store and buys an item (through the store API until the window exists).

## Depends on
- [Convert DS items to ITM with icons](/tasks/item-itm-conversion.md)
