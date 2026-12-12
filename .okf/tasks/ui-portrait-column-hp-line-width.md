---
type: task
title: 'UI mix: the portrait column cuts long HP lines'
description: 'A 3-digit HP line ("165/165 Okay") is wider than the 122 px label in the 150 px portrait column, so its status word is cut off (seen in DS2, where PCs reach 3-digit HP).'
status: draft
task_state: done
parent: ui-portrait-column-ds2
priority: 6
size: S
depends_on: [/tasks/ui-portrait-column-ds2.md]
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py, tests/scenarios/ds2_ui_portrait_column.json]
tags: [ui, ds2]
verify: [ds2_ui_portrait_column, ui_portrait_column]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:40:00Z
---

# UI mix: the portrait column cuts long HP lines

**Proposed (agent, 2026-12-10)** from [ui-portrait-column-ds2](/tasks/ui-portrait-column-ds2.md).

## Goal
Every PC's "HP/max Status" line shows in full in the portrait column.

## Why
In the `ds2_ui_portrait_column` shot (1280x720, D2RG32, pregen party), PC 4's line shows "165/165" with no "Okay": the label (`DSPortraitColumn._Slot`: x 4, width `COL_W - RIM - 4` = 122 px, `NORMAL` font, single line) is too narrow for 3-digit HP plus the status word. `QueryText` still returns the full text, so the scenario's assert passes. DS1 PCs rarely reach 100 HP, so DS1 hides it; DS2 shows it at the start.

## Do
- Make the line fit: a smaller font for long lines, dropping "Okay" when it does not fit (keep the other status words), or two lines. Keep within the column's rim.
- In the DS2 scenario, check that the text fits the label (or a shot label that names PC 4's full line).

## Done when
The DS2 shot shows "165/165 Okay" (or the chosen short form) in full for PC 4, and `ui_portrait_column` still passes.

## Result
**Result (2026-12-12):** done. `DSPortraitColumn.HPLine` measures the line with DSFONT's glyph widths (`GLYPH_W`, from `tools/fonts.py`; GemRB's Python cannot measure text) and shows the first form that fits the 122 px label (`LINE_W`): "hp/max Status", "hp/max" (Okay only; the yellow colour says it), "hp Status", "hp Poison", "Status". DS2 shot (D2RG32, 1280x720): PC 4 reads "165/165" in full, PCs 1-3 "48/48 Okay", "64/64 Okay", "24/72 Okay". No smaller font exists (fonts.2da maps every font to DSFONT) and the 720 px column has no room for two lines. `ds2_ui_portrait_column` checks each line equals `HPLine` and fits its label, plus a table of cases (165/165 Okay -> "165/165", Poisoned -> "165 Poison", -5 Down -> "-5 Down").
