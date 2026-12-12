---
type: task
title: 'Art 3D: render the UI pieces the tools cut pixel by pixel (slots, scroll bar, title bar, portrait frame)'
description: 'The UI art ui3d-panels left as DS pixels because storeui/uimixui crop or recolour its raw pixels: slot and scroll-bar art 13007, title bar 10001, portrait frame, DS2 note sheet 12001; render them through tools/ui3d.py and teach those tools a 3x source.'
status: draft
task_state: proposed
priority: 8
size: S
parent: ui3d-panels
depends_on: [/tasks/ui3d-panels.md]
touches: [tools/ui3d.py, tools/storeui.py, tools/uimixui.py, tools/dialogui.py, art/ui3d/]
tags: [art, ui, blender]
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
