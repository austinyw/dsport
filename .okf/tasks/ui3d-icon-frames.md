---
type: task
title: 'Art 3D: render the UI-mix icon slot box (ICON 11100) and the stone-framed ICONs (10000 up)'
description: 'uimixui still builds every DSI<id>.bam from DS pixels: the slot box ICON 11100 behind the plain icons and the stone frame the ICONs from 10000 carry; render them through tools/ui3d.py like the BMP pieces.'
status: draft
task_state: proposed
priority: 8
size: S
parent: ui3d-raw-pieces
touches: [tools/ui3d.py, tools/uimixui.py, art/ui3d/]
tags: [art, ui, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T23:30:00Z
---

# Art 3D: render the UI-mix icon slot box and the stone-framed ICONs

**Why:** [ui3d-raw-pieces](/tasks/ui3d-raw-pieces.md) rendered every BMP the UI tools cut (`grep` of startui, optionsui, dialogui, storeui, uimixui: no BMP left outside `ui3d.swap`), but `uimixui.icon_face` still uses ICON chunks as DS pixels: the slot box ICON 11100 (`SLOT`, scaled nearest to 68x68 behind every icon below 10000) and the ICONs from 10000 (`FRAMED`), which carry their own stone frame. In the UI-mix action bar and menu buttons these sit next to the rendered stone rim (`DSUSRR`, `DSUSRB`).

**Justification:** the last UI pieces with DS's flat pixels beside rendered stone; same pipeline, so small.

## Do
- Let `ui3d.prepare` read ICON chunks as well as BMPs (an `ITEMS` key such as `('ICON', 11100)`), render 11100 in both games.
- For the framed ICONs (10000 up): render only the frame (the icon's opaque ring outside its picture) or the whole icon; pick the one that keeps the picture readable, and show both to the user if unsure.
- `uimixui.icon_face`: take the render through `ui3d.swap` and `ui3d.resample` to BTN (Lanczos).
- Before/after sheet (`ui3d.py sheet`) of a few `DSI*.bam` frames per game.

## Done when
The UI-mix icon buttons show rendered stone in both builds, and both gates pass.
