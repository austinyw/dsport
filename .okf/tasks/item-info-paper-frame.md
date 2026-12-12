---
type: task
title: 'Item info window on the paper pop-up'
description: 'Dress GemRB item info window (GUIINV window 5, InventoryCommon.UpdateItemDisplay) in the paper pop-up art DSPAPI / DSPAP pieces, as DS2 item pop-up (capture 019), in both games.'
status: draft
task_state: proposed
parent: note-window-paper-frame
priority: 6
size: M
touches: [gemrb/GUIScripts/darksun, tools/dialogui.py, tests/scenarios]
tags: [ui, art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

**Opened (agent, 2026-12-12):** follow-up of [note-window-paper-frame](/tasks/note-window-paper-frame.md).

## Goal
DS2 shows an item's name and buttons on a small paper pop-up (capture 019, BMP 15000 = DSPAPI, 111x87 at 3x). GemRB shows the item info in the demo pack's GUIINV window 5 (name, icon, description text area, right button: Read / Use / Talk; DSNote already turns it into Read for notes).

## Do
- Wrap `InventoryCommon.UpdateItemDisplay` (as DSNote does; chain with it) to set the window's background to a paper sheet built from the DSPAP pieces (`dialogui.assemble`) at the window's size, written in Stage A for both games.
- Text colours that read on paper (DS2 ink 113,12,0, as DSNote.INK); keep the description scrollable.
- Scenario in each game with a shot of an item's info window.

## Justification
The user likes the paper frame for notes and the item pop-up (2026-12-04); the info window is the port's item pop-up.
