---
type: task
title: 'DS1: only preservers may use scrolls; name scrolls by their spell'
description: 'DS1 lets only preservers use scrolls (cluebook p124), but the converted scroll''s cast header has no class usability, so any PC can cast it. All 19 scrolls are also just named "Scroll".'
status: draft
task_state: done
parent: ds1-scroll-learning-int
priority: 6
size: S
touches: [tools/items.py, tools/rules.py, gemrb/GUIScripts/darksun/GUIINV.py, tests/scenarios/scroll_learning.json]
tags: [rules, items]
verify: [scroll_learning]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS1: only preservers may use scrolls; name scrolls by their spell

## Context
Cluebook p124: "Only preservers can use scrolls." [ds1-scroll-learning-int](/tasks/ds1-scroll-learning-int.md) gave copyable scrolls a cast header (opcode 146/148). GemRB's "Read" (learn) is offered only to `MAGE` class rows (`InventoryCommon`), but `tools/items.py` writes no ITM usability bits (0x1E), so any PC can cast the scroll from the quick slot. DS1 names every scroll "Scroll" and shows the spell icon in the item summary. The port's description does not say which spell the scroll holds.

## Approach
1. Set the ITM usability bits so that only classes with a preserver (`MAGE`) member can use a scroll. Check how GemRB maps the port's class rows to the usability flags (`itemuse.2da`, CanUseItemType).
2. Name or describe each scroll by its spell (catalogue name), e.g. in `describe`.
3. Click Read in the real inventory: `InventoryCommon.ReadItemWindow` shows strrefs 10830/10831 (learned / failed) and plays `GAM_44`/`EFF_M10`, but the port's `dialog.tlk` has only about 9400 strings. Give it DS text, and check that the error window opens in the darksun GUI.
4. Add a scenario step: a fighter cannot use the scroll, a preserver can.

## Done when
Only preservers can use a scroll, the item text names its spell, and all scenarios pass.

## Result (2026-12-06)
- `tools/rules.py`: gave `psionicist` usability bit `0x40`, non-BG2 combos `0x100000` (non-preserver) / `0x20000000` (preserver), and exported `PRESERVER_ONLY_USE` (`0x40725EC0`).
- `tools/items.py`: added `usability=0` to `write_itm` (offset `0x1E`), set `PRESERVER_ONLY_USE` on all 19 DS1 wizard scrolls (`DI01400`–`DI01418`), named each `Scroll: <spell>`, and added spell/preserver lines to `describe`.
- `gemrb/GUIScripts/darksun/GUIINV.py`: patched `InventoryCommon.OpenErrorWindow` and `ReadItemWindow` to display DS text on `GUIINV` window 7 (`WIN_INVERR`) without missing BG2 strrefs (`10830`/`10831`/`11973`) or sounds (`GAM_44`/`EFF_M10`).
- `tests/scenarios/scroll_learning.json`: verified all 19 scroll names/descriptions, preserver-only `CanUseItemType`, real inventory Read button hidden for fighters and working for preservers (`WIN_INVERR` on learn and already-known).
