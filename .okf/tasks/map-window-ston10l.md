---
type: task
title: 'Map window STON10L warning'
description: 'Opening the area map logs "Couldn''t find ''STON10L''" (bmp/mos/png/pvrz); find who asks for it and ship or drop it.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tests/scenarios/map_window.json, tests/scenarios/area_load_screen.json, gemrb/GUIScripts/darksun/LoadScreen.py]
tags: [gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T19:30:00Z
---

# Map window STON10L warning

## Goal
Scenario `map_window` (seen 2026-12-02, map-note-flags) logs `[ResourceManager/WARN]: Couldn't find 'STON10L'... Tried STON10L.bmp STON10L.mos STON10L.png STON10L.pvrz`. No GUIScript (ours or the shipped ones) names it, so it is probably a background MOS referenced from a demo CHU (`GUIMAP.chu` or a window it opens). Find the reference, then either ship a suitable image (from DS1 art) or point the window at one we have; add `{"no_log": "Couldn't find 'STON10L"}` to `map_window`.

**Result (2026-12-03):** not the map: the engine's window frame (`WindowManager::WinFrameEdge`, `STON10L/R/T/B` at widths of 1024 and up), which it draws for any non-borderless window smaller than the screen. The window was our modal load screen (`darksun/LoadScreen.py`, shown before the first area loads); the map window alone does not trigger it (checked with the demo's GUIMA). DS has no frame art, so the load screen is now `WF_BORDERLESS`; `map_window` and `area_load_screen` check that no STON lookup is logged. Notes in [Area transition screens](/engine/area-transition-screens.md).

## Context
- [IE binary formats](/conversion/ie-binary-formats.md), "Minimap MOS fits the map control".

## Done when
`map_window` runs without the STON10L warning and the shot still looks right.
