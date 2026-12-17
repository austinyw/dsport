---
type: task
title: 'Notes and item pop-ups on the paper frame'
description: 'Show readable items (scrolls, letters, decrees) and item descriptions on the DS2 torn-parchment sheet, and look for other text windows it suits (journal, text screens).'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/ui-ds2-frame-art.md]
touches: [gemrb/GUIScripts/darksun, tests/scenarios, tools/notes.py, tools/build_ds2.py]
tags: [ui, art]
verify: [ds2_note_paper_frame, scroll_learning, ui_window_ids, ds2_loot_bone_frame]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T00:00:00Z
---

# Notes and item pop-ups on the paper frame

**Opened (agent, 2026-12-04):** follow-up of [ds2-captures-2026-12-04](/tasks/ds2-captures-2026-12-04.md).

## Goal
User (2026-12-04) likes DS2's paper frame for notes (captures 019 item pop-up and 020 note text in [DS2 screen captures](/reference/ds2-captures.md): cream parchment, torn and burnt edges, dark red text). Use it in the port where it fits, in both games.

## Do
- Find how the port shows a note's text today (DS1 decree scroll, DS2 scroll from Matthias: which GPL statement, which GemRB window) and how an item's description is shown.
- Put the note text on the paper sheet from [ui-ds2-frame-art](/tasks/ui-ds2-frame-art.md), with a text colour that reads on it.
- Then the item description / pop-up, if GemRB's item info window can take the art.
- List other windows it would suit (journal, chapter/text screens, the inventory figure's background as in DS2) and file a task for each one worth doing.

## Done when
A scenario reads a note and its shot shows the text on the paper sheet; all scenarios pass; candidates for further use are filed.

## Depends on
- [ui-ds2-frame-art](/tasks/ui-ds2-frame-art.md)

## Result
**Result (agent, 2026-12-12):** done for notes; the item pop-up and the other paper uses are filed as proposed tasks.
- **How notes were shown before**: not at all. A DS2 note is a USE handler on a carried item (`CREATE_USE_TRIGGER(addr, chunk, name(-oid))`, most in MAS 99; Matthias' orders = item 30027 -> GPL 26@0x0001) that prints `"BOOK"` (DS2's switch to the paper sheet), the text, then `gstr[2|3]`. GemRB runs no script when an inventory item is used, and the translator never wrote these texts (the Bakula text was in no `.tra`). DS1 prints no BOOK anywhere: it has no notes; its "decree scroll" (capture 005) is the announcer dialog S002F611 in the stone panel. Item descriptions show in GemRB's item info window (demo GUIINV window 5, `InventoryCommon.UpdateItemDisplay`).
- **Built**: `tools/notes.py` (Stage A, DS2) reads the literal BOOK pages of 11 items into `override/dsnotes.2da` (ITM -> strref; `notes.py` run alone lists them). `gemrb/GUIScripts/darksun/DSNote.py` (UI module, window `WIN_NOTE` 87 in `DSUIMix.WINDOW_IDS`) turns the item info window's idle right button into **Read** for those items; it opens the note on DSNOTE (DS2's sheet, 876x525) in DS2's ink (113,12,0, sampled from capture 020), Done / Esc / Enter close it.
- **Proof**: `ds2_note_paper_frame` passes (15 s): the table has the note for DI30027 and none for DI03212; DI30027's info offers Read, DI03212's does not; a real click on Read closes the info window and opens WIN_NOTE (876x525) whose text holds "Bakula," ... "Matthias"; Done closes it. Shot `note_open`: Matthias' note in dark red on the torn parchment over the game, Done bottom right.
- **Not taken**: BOOK pages behind a CALL_LOCAL / COMPARE / EXIT_GPL (30032, 30035/30036/30044, 30050, 30065), narration lines and all other effects of item USE handlers -> [ds2-item-use-handlers](/tasks/ds2-item-use-handlers.md).
- **Follow-ups (proposed)**: [item-info-paper-frame](/tasks/item-info-paper-frame.md) (the item pop-up, both games), [inventory-paper-sheet](/tasks/inventory-paper-sheet.md), [ds1-decree-scroll](/tasks/ds1-decree-scroll.md), [ds2-item-use-handlers](/tasks/ds2-item-use-handlers.md). Not filed: the journal (DS has no journal window to copy, and the stone one matches the rest of the UI mix) and chapter/text screens (the port has none that show prose).
