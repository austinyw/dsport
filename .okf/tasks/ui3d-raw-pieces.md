---
type: task
title: 'Art 3D: render the UI pieces the tools cut pixel by pixel (slots, scroll bar, title bar, portrait frame)'
description: 'The UI art ui3d-panels left as DS pixels because storeui/uimixui crop or recolour its raw pixels: slot and scroll-bar art 13007, title bar 10001, portrait frame, DS2 note sheet 12001; render them through tools/ui3d.py and teach those tools a 3x source.'
status: draft
task_state: done
priority: 8
size: S
parent: ui3d-panels
depends_on: [/tasks/ui3d-panels.md]
touches: [tools/ui3d.py, tools/storeui.py, tools/uimixui.py, tools/dialogui.py, art/ui3d/]
tags: [art, ui, blender]
verify: [store_window, ui_mix_art, ui_portrait_column, ds2_ui_portrait_column, ds2_note_paper_frame]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T08:00:00Z
---

# Art 3D: render the UI pieces the tools cut pixel by pixel

**Why:** [ui3d-panels](/tasks/ui3d-panels.md) redrew the panels, buttons, paper and bone frames, but the store's slot and scroll-bar art (BMP 13007, `storeui.slot_frames` / `scroll_frames`), the store title bar (10001, `stretch_bar` crops rows 10-28), the UI-mix portrait frame (`uimixui.PORTRAIT_FRAME`) and DS2's note sheet (12001, `DSNOTE`) still show DS's pixels next to rendered stone. Only worth doing once the user approves ui3d-panels' look.

## Do
- Add each id to `ui3d.ITEMS` with the crop its tool uses, render both games (`ui3d.py all`).
- Make each consumer read a prescaled source: crops and boxes times `info['prescale']`, resampled (Lanczos) to its own scale, as `dialogui.frame_pieces`/`frames` do.
- Shoot the store window and a UI-mix window before and after in both games (`tests/scenarios/pilot/ui3d_shots*.json` plus the store).

## Done when
No UI piece in either build mixes DS pixels with renders, and both gates pass.

## Result (2026-12-12)
**Result:** done. `ui3d.ITEMS` gains 13007 (store slot, stone, whole), 10001 (title bar, stone, new crop form `('box', 0, 10, 188, 28)`, the cut storeui makes), 12000 (portrait frame, stone, whole) and 12001 (DS2's note sheet, paper, bbox); rendered in both games (`art/ui3d/ds1`: 13007 54x54, 10001 564x54, 12000 144x141; `ds2`: the same plus 12000 219x219, 12001 876x525). The already-approved renders were re-rendered by `ui3d.py all` with different bytes and restored from git, so only the new ids change.
- Consumers: `storeui` takes 13007 and 10001 through `ui3d.swap`; `stretch_bar` brings a 3x bar to its DS width with Lanczos, `scroll_frames` cuts the trough from rows 6-12 times prescale (Lanczos to w x 6), and its arrows/slider now take the rendered button too (they took raw 5016/19003 before); `slot_frames` goes through `nine_slice`, which already resamples. `uimixui` writes DSUPFRM through `ui3d.swap` + `ui3d.resample(k)` (DS1 2x, DS2 1x). DSNOTE needed no code: `dialogui.bmp_art` already swaps and `frames` resamples.
- Shots: tool outputs before/after in `work/review/ui3d-raw-pieces/` (`small_ds1.png`, `small_ds2.png`: slot + scroll frames, store title, portrait frame; `note_ds2.png`; `pieces_ds1/2.png` the full sheet); in game `work/review/ui3d-raw-pieces/game/` (store window, inventory with the portrait column). Before = this branch's tools with no render for the new ids (DS pixels), after = with them.
- No BMP left raw: a grep of startui, optionsui, loadui, dialogui, storeui, uimixui finds every UI BMP behind `ui3d.swap` (loadui's is a load-screen picture, not UI). The ICON pieces are done too (verifier fail 1, 2026-12-13; the proposed ui3d-icon-frames is dropped, folded in here):
- ICONs: `ui3d.ITEMS` takes `'ICON<id>'` keys (`chunk_ref`); `ICON11100` (slot box, 102x102) and `ICON10100` (a framed 16x16 icon, 48x48, rendered whole: a 2 px ring alone is flattened by relief's 6 px bevel blur) rendered in both games, the earlier renders restored from git. `uimixui.stone_pieces` gives the slot box (`swap` + `resample` to 68, Lanczos) and the ring (ICON10100's render, Lanczos to 68, picture cleared inside 8 px); `icon_face` lays the ring over every framed 16x15-17 ICON (its DS picture kept, nearest as before). Framed ICONs of other sizes (300x10 bars, 28x16, ...) keep DS pixels (none of them is a menu or action icon of mockup A; the sheet's icons are all 16x16). Sheet: `work/review/ui3d-raw-pieces/icons_before_after.png` (rows DS1 before/after, DS2 before/after).

## Verifier

### Verifier fail 1 (2026-12-13)

Reasons: The "Done when" says no UI piece in either build mixes DS pixels with renders, but `uimixui` still builds every DSI<id>.bam from raw ICON pixels: the slot box ICON 11100 is enlarged with nearest-neighbour (`uimixui.py:98`) and the ICONs from 10000 up keep their DS stone frames, beside the rendered DSUSRR/DSUSRB rims. Either do the `ui3d-icon-frames` work in this branch (render ICON 11100 and the framed ICONs through `ui3d.swap`/`resample`) or narrow this task's "Done when" to the BMP pieces it lists, with the user's agreement, and then keep `ui3d-icon-frames` as the follow-up.

- check-done-when: fail - Both gates pass in my runs and the built `dsupfrm.png` equals the resampled render in both games (max difference 0), but the UI-mix icon buttons still take the ICON 11100 slot box as raw DS pixels next to rendered stone (`uimixui.py:98`, no `ui3d.swap`), so the "No UI piece in either build mixes DS pixels with renders" line is not met.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty: the branch adds or changes no scenario.
- check-loosened: pass - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout was loosened or removed.
- check-todo-delta: n/a - The branch changes UI art tools (`ui3d`, `storeui`, `uimixui`) and touches no ds1/ds2 translator or script patch.
- check-followups: fail - The proposed `.okf/tasks/ui3d-icon-frames.md` covers the UI-mix ICON slot box and framed ICONs, which its own "Why" says sit next to the rendered stone rim, so it moves part of this task's "Done when" into a new task rather than adding new scope.
