---
type: task
title: 'UI mix: lay out the in-game screen (DS panels with BG2 sidebars, action bar)'
description: 'Design the in-game screen that mixes DS1 and BG2: where the portraits, menu buttons, action bar and message log sit, and which DS1 art frames them. Deliver mockups for the user to choose from.'
status: draft
task_state: done
verify_none: design deliverable (mockup PNGs, a standalone mockup script and docs); no build input, scenario or run tool changes
priority: 4
size: M
depends_on: []
touches: [tools/uimix_mockups.py, .okf/ideas/ui-mix.md]
tags: [ui, design]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: lay out the in-game screen (DS panels with BG2 sidebars, action bar)

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
A chosen layout that the UI tasks build to.

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it).

## Do
- Collect DS1's own screen pieces (captures and RESOURCE.GFF panels) and BG2's layout (portrait column, left menu column, bottom action bar, message log).
- Build 2-3 full-screen mockups at the port's resolution from real DS art pieces (Pillow), write them to `build/ui-mix/`, and describe each in the idea page.
- File a short `needs-user` task `ui-mix-layout-choice` with the mockup paths for the user to pick one; this task ends `done`.

## Done when
The mockups exist, the idea page describes them, and the choice task is filed.

## Result (2026-12-06)
`tools/uimix_mockups.py` draws three 1920x1080 mockups from DS1 art (dialog panel, ICONs, PORT faces, BMP 12000 frame, FONT 100) over the arena capture at 3x: A BG2 columns, B DS1 open screen, C bottom console; written to `build/ui-mix/` (copies in the main checkout's `build/ui-mix/`). Described in [UI mix](/ideas/ui-mix.md) "Layout mockups"; the user picks in [ui-mix-layout-choice](/tasks/ui-mix-layout-choice.md), and the eight UI-mix tasks now depend on that choice instead of this task. No build input changed.
