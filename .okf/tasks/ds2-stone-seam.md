---
type: task
title: 'UI mix: hide the seam in DS2''s stone panel'
description: 'DS2''s stone (BMP 12003) shows horizontal seams every ~126 px where the nine-slice repeats its centre tile; make the tiles meet without a line.'
status: draft
task_state: done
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

## Result
Result: done 2026-12-12. Cause: 12003 shades from ~130 (row 8) to ~102 (row 49). `dialogui.CENTRE_ROWS` tiles the centre from the flat rows 19-43 (119-122), and `dialogui.RIM_ROWS` tiles the left/right rims from rows 26-36. Row 26-36 is needed because the left rim keeps shading 132 -> 102 inside 19-43: the gate run's record shot still had a +28 step every 75 px in its left rim (x 166-180). Largest row step on a DS2 960x640 slice: centre 1.6, left rim 24.7 -> 6.0, right 15.3 -> 9.3. On the gate run's record shot (before RIM_ROWS) the centre and right rim had no step > 18. DS1 sets neither row band, so its pieces are unchanged (8/8 byte-identical in the first round).
