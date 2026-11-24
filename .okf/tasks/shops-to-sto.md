---
type: task
title: 'Merchants as STO stores'
description: 'Turn DS merchant item menus into IE stores with a BG2-style shop UI.'
status: draft
task_state: open
priority: 2
size: L
depends_on: [/tasks/item-itm-conversion.md]
touches: [tools/translate/dlgbuild.py, tools/ie/formats.py, gemrb/GUIScripts/darksun/]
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
DS merchants (e.g. G2110001, whose item menus cause 1,274 stale reads) open a store; the UI follows BG2 shops ([idea](/ideas/bg2-style-shops.md)).

## Approach
Detect SHOP (op 0x24) and the merchant menu idiom; write STO files with the merchant stock (special class 6 items tend to be shop stock); `StartStore`. A shop GUI script based on the BG2 layout.

## Done when
A scenario opens a merchant store and buys an item; the stale reads in G2110001 are gone.

## Depends on
- [Convert DS items to ITM with icons](/tasks/item-itm-conversion.md)
