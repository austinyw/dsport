---
type: task
title: 'Rendered sprites: kiln''s reference-image method on the thri-kreen turnaround sheet'
description: 'Build the thri-kreen from the user''s stocky turnaround sheet with blender-kiln''s reference-fidelity method (silhouette measured from the pixels, detail inventory, review rounds against the sheet), on render_sprites.py''s rig, and compare it with the sheet, the scripted figure and the first kiln figure.'
status: draft
task_state: open
parent: sprite3d-kiln-trial
priority: 5
size: M
depends_on: []
touches: [tools/blender/kiln_sheet.py]
tags: [art, sprites, blender, needs-quiet]
verify_none: 'art trial: a standalone Blender script and review shots against the sheet'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T22:30:00Z
---

# Kiln's reference-image method on the thri-kreen sheet

**Opened (user, 2026-12-18):** after [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md), whose kiln thri-kreen was a remake of the scripted figure (its volumes and rig) with only the sheet's wrist/ankle bands added. The user is "not sure I like the first route" and asked for the second test: kiln building from the sheet itself.

## Input
`art/turnaround_sheets/ds1_00291_thrikreen_stocky.jpg` (main checkout, gitignored; the user's own sheet): front, three-quarter, side and back views. Reference only for shape and colour roles; the game's colours come from the CRE palette (clown-colour roles).

## Do (kiln's `references/reference-fidelity.md`, read in full first)
1. Inventory the sheet's details (head and eyes, antennae, mandibles, thorax plates, four arms with spiked forearms and clawed hands, bands, digitigrade legs with spurs, the large segmented abdomen) and measure the silhouette from the pixels (front and side widths per height), scaled to the figure's height in render_sprites.py.
2. Build it scripted by kiln's creature rules (one skin, thin hard parts rigid), on THRI_BONES or a rig that keeps its bone names, so render_sprites.py's sequences drive it; joints where the sheet bends.
3. Review rounds against the sheet (kiln's two correction rounds for a reference image): side-by-side renders in the sheet's four views, the differences listed and fixed.
4. Render it through render_sprites.py (stand, walk, attack, 8 directions) and write sheets: the turnaround sheet, the new figure, the scripted figure and the first kiln figure at game zoom and x3, to `work/review/sprite3d-kiln-sheet-fidelity/`.

## Done when
The comparison sheets exist with the differences from the painting named, and the route-choice question ([sprite3d-kiln-route-choice](/tasks/sprite3d-kiln-route-choice.md)) has this result added.
