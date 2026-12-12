---
type: task
title: 'UI mix: hide the seam in DS2''s stone panel'
description: 'DS2''s stone (BMP 12003) shows horizontal seams every ~126 px where the nine-slice repeats its centre tile; make the tiles meet without a line.'
status: draft
task_state: in-progress
parent: ui-record-window-ds2
priority: 8
size: S
touches: [tools/dialogui.py, tools/uimixui.py]
tags: [ui, ds2, art]
verify: [ui_record_window_ds2, ds2_ui_portrait_column, ui_mix_art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T17:25:00Z
---

# UI mix: hide the seam in DS2's stone panel

## Goal
UI-mix windows and the dialog window on DS2 show the stone without the horizontal seam lines.

## Justification
The record shot `ui_record_window_ds2` (task ui-record-window-ds2) shows four light horizontal lines across the 960x640 window (at about 150, 275, 400, 525 px from its top): `dialogui.nine_slice` repeats BMP 12003's 126 px centre tile and its top and bottom edges do not match. Every DS2 UI-mix window (`DSUS<k>.png`, `uimixui.panel_pieces`) and DS2's dialog window carry it ([UI mix](/ideas/ui-mix.md), "Limit"). DS1's BMP 3007 tiles cleanly.

## Do
- Find the seam's cause in the centre tile (edge rows lighter, or the tile's height off by a row) and make the repeat seamless for DS2 only: e.g. mirror every other tile vertically, or crop the tile's edge rows; keep DS1's pieces byte-identical.
- Compare `uimixui.py --sheet` before and after; rerun `ui_record_window_ds2` and `ds2_ui_portrait_column` with shots.

## Done when
The DS2 record shot shows no horizontal seam and DS1's stone pieces are unchanged.
