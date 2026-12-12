---
type: task
title: 'Rendered sprites: judge the SDXL-painted figures'
description: 'Look at the clean vs SDXL-painted figure sheets (human, thri-kreen) on the 3D-rebuilt D1RG02 and say whether the painted wear reads at game zoom, compared with the grime pass, and which (if any) to ship.'
status: draft
task_state: proposed
priority: 7
size: S
parent: sprite3d-sd-textures
depends_on: [/tasks/sprite3d-sd-textures-run.md]
touches: []
tags: [art, sprites, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Rendered sprites: judge the SDXL-painted figures

## For the user
After [sprite3d-sd-textures-run](/tasks/sprite3d-sd-textures-run.md), the sheets in `D:\Downloads\gemrb\dsport\work\review\sprite3d-sd-textures\` show each figure clean (row 1) and painted (row 2) at the game's scale, shown at 2x, clowned as the BAM build does. Compare with the grime sheets in `work\review\sprite3d-grime-pass\` ([sprite3d-grime-choice](/tasks/sprite3d-grime-choice.md)).

Questions:
1. Does the painted wear read at game zoom, or does it blur away (a figure is about 80 px tall, so a 1024 px painted view shrinks about 12x)?
2. Painted, grime pass, both, or neither?
3. If painted: stronger (a smaller `--sigma` in `sprite3d_paint.py detail`, or a wider clamp than 0.5-1.5)?

## Done when
The user has answered; a follow-up task ships the choice (re-render the figures' BAMs).
