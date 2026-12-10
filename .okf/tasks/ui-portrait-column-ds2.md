---
type: task
title: 'UI mix: check the portrait column in DS2'
description: 'Run the portrait column in the DS2 game with a DS2 scenario and a shot: DS2 faces are 72x72 (portraits.py S size), the DS1 frame opening is about 68 px at 2x, so the face may cover the frame rim.'
status: draft
task_state: in-progress
parent: ui-portrait-column
priority: 6
size: S
depends_on: [/tasks/ui-portrait-column.md]
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py, tests/scenarios/ds2_ui_portrait_column.json]
tags: [ui, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T02:00:00Z
---

# UI mix: check the portrait column in DS2

**Proposed (agent, 2026-12-10)** from [ui-portrait-column](/tasks/ui-portrait-column.md).

## Goal
The portrait column looks right and works in DS2 too.

## Why
`ui_portrait_column` runs only in DS1 (it starts in D1RG2A). `DSPortraitColumn.Face` shows DS1 faces as their 2x `D1PnnnM` (64x64) inside the `DSUPFRM` frame; DS2's small portraits are 72x72 already, and the frame's opening is about 68 px, so a DS2 face may cover the frame's inner rim. No one has looked at the column in DS2.

## Do
- A DS2 copy of the scenario (a DS2 start area, a real click selects, a real double click opens the inventory) with a shot of the column.
- If the DS2 faces overlap the frame, pick a fitting picture in `Face` (or crop) and say how in [UI mix](/ideas/ui-mix.md).

## Done when
The DS2 scenario passes and its shot shows the faces inside the frames.
