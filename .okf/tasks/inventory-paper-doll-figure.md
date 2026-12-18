---
type: task
title: 'Inventory: no character figure on the paper doll'
description: 'The darksun inventory window shows no figure on the paper doll in either game (harness shots of inventory_paper_sheet / ds2_inventory_paper_sheet, before and after the paper sheet); find out why and draw the PC figure on the sheet.'
status: draft
task_state: proposed
parent: inventory-paper-sheet
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/GUIINV.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

**Opened (agent, 2026-12-17):** follow-up of [inventory-paper-sheet](/tasks/inventory-paper-sheet.md).

## Goal
DS2 draws the PC's figure on the inventory's paper sheet (captures 011-015 in [DS2 screen captures](/reference/ds2-captures.md)). The port's inventory paper doll (GUIINV.chu window 2, control 50) shows nothing but the legs slot icon in both games: see `work/inventory-paper-sheet/*_before.png` and `*_after.png` in the main checkout (Torvak in DS1, Ar'Anda in DS2). Nobody checked if that is the harness's run only or the real game too.

## Do
- Check in a harness run what `PaperDoll` / `GUIINV.UpdateInventoryWindow` sets on control 50 (`SetAnimation`, `PaperDoll.StanceAnim = "WK"`) and whether the PC's animation has that stance's BAMs.
- Fix it so the figure stands on the DSINVPAP sheet, with a scenario and a shot per game.

## Justification
Without a figure the paper sheet is an empty page; DS2's inventory is built around the figure on it.
