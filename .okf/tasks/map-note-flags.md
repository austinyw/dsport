---
type: task
title: 'Map note flags BAM'
description: 'Opening the area map logs "Couldn''t find FLAG1.bam": GemRB loads it for map-note markers and the demo data has none.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [tools/build_game.py]
tags: [gui, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:30:00Z
---

# Map note flags BAM

## Goal
Every `IE_GUI_MAP` control loads `FLAG1.bam` (`GUIScript.cpp`, `CreateView` case `IE_GUI_MAP`); `MapControl` draws map notes with its frames (cycle 0, frame = note colour) and falls back to a 5 px radius for note clicks. The port has no `FLAG1`, so opening the area map logs a ResourceManager error (seen in scenario `map_window`, minimap-mos-size, 2026-12-01). Ship a small `FLAG1.bam` (one cycle, a frame per note colour) or decide map notes are not used and filter the error.

## Context
- [IE binary formats](/conversion/ie-binary-formats.md), "Minimap MOS fits the map control".

## Done when
`map_window` runs without the FLAG1 error; if notes are kept, a note added with `GemRB` shows a flag in the shot.
