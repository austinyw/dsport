---
type: task
title: 'Rendered sprites: kiln''s reference-image method on the thri-kreen turnaround sheet'
description: 'Build the thri-kreen from the user''s stocky turnaround sheet with blender-kiln''s reference-fidelity method (silhouette measured from the pixels, detail inventory, review rounds against the sheet), on render_sprites.py''s rig, and compare it with the sheet, the scripted figure and the first kiln figure.'
status: draft
task_state: done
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

## Result (2026-12-18)
`tools/blender/kiln_sheet.py` (modes `build`, `render`, `slide`); outputs in `work/review/sprite3d-kiln-sheet-fidelity/` (main checkout). Look at `compare_game_zoom.png` and `compare_x3.png` (rows: scripted, kiln 1, kiln 2 from the sheet, kiln 2 roles; the sheet underneath) and `round2_vs_sheet.png` (the sheet's front, side, back over the model's).

- **Measured, not eyeballed (kiln §1-2)**: the sheet's cut-out views (sprite3d-image-to-mesh-trellis-run's `stocky_{front,left,back}.png`, one scale) measured in 40 bands (full and core width, runs); 18 joints read off the gridded views (`grid_front.png`, `grid_left.png`). Scale assumed: head top 1.79 m (the sheet has none), so the leg root stands at 1.06 m and the figure is about the scripted one's size (antennae 1.95 m). Rig: THRI_BONES' names and parents, joints where the sheet bends (knee forward, hock back, a long clawed foot); the walk's IK runs on this leg (`SHEET_LEG` replaces render_sprites.LEG while it renders).
- **Build (kiln's creature rule)**: one skin of 38 metaball volumes, voxel 8 mm, QuadriFlow 6,760 faces, 375.7 vertices per deform bone, 2.9 s; 48 rigid parts (back shell, shoulder plates, eyes, mandibles, antennae, forearm and shin spikes, claws, heel spurs, wrist and ankle bands). Colours from the sheet's palette (kiln §4: 10/50/90 % luminance samples per region, recorded in PALETTE's comment); the abdomen's segments alternate chitin / plate.
- **Two correction rounds (kiln §5)**, scored by kiln's `fidelity_check.py` against alpha cut-outs of the sheet (`ref/`; the side view runs as kiln's `right`, its `left` camera sees the mirror side): silhouette IoU front 0.75 -> 0.77, side 0.68 -> 0.68, back 0.72 -> 0.73 (`review_r1_*`, `review_r2_*`). Round 2 fixed the narrow head (brow flare), thin hand fans (palms, thicker claws), hands hanging behind (moved forward in side view), a short back shell, thin shins and feet, lower legs too close. Round 0 also found a calibration bug: a new metaball ellipsoid's size defaults to (1.2, 0.8, 1.0), the calibration read its long axis, and every volume came out about 17 % small until the factor was measured at size 1 (radius 1, size 1 -> surface at 0.732).
- **Bug found and fixed**: the walk's foot key (`psi + thigh + shin`) relies on the mannequin's foot bone pointing exactly -Y (Blender flips such a bone's X axis); a foot bone sloping to the toe pitched the foot the wrong way and lifted it 0.04-0.18 m through the stance. The foot bone now points -Y like the mannequin's.
- **Feet in the walk** (`slide` mode, `model/slide_*.json`): each foot's lowest point (skin, claws, spur) moves back 0.117-0.126 m per stance frame against the game's 0.128; with the sideways drift the slip is mean 38.8 mm, max 71.3 mm per frame, vs the scripted thri-kreen 28.8 / 39.2 mm measured the same way. The drift is the shared walk's pelvis twist turning the planted leg; this figure's feet land further from the hip axis, so it slips more (max about 4 px at game zoom).
- **Cost**: build 2.9 s; render 30 s (272 frames + role pass, stand/walk/attack) vs 27 s kiln 1 and 26 s scripted. Agent time about 90 minutes including the two bugs. Licences: all scripted here; the sheet is the user's.

### How it differs from the painting
- **Surface**: smooth, rubbery tubes and blobs where the painting has angular, layered chitin plates with dark seams and painted highlights; kiln's check puts the model's texture detail at a quarter of the sheet's in every band (e.g. front band 1: 0.024 vs 0.094). Metaballs give soft volumes; the plates, ridges and segment edges would need sculpted or modelled hard-surface shells, or baked painted textures.
- **Shape**: the silhouette is close (IoU 0.68-0.77), but the shoulder plates read as balls, the back shell as a dome that from the game's 50-degree camera hides the head in the south-facing frames, and the head lacks the sheet's wedge face and plated mandibles.
- **Limbs**: the arms are round tubes, not the sheet's spiked, segmented forearms; the hands are claw fans rather than the sheet's knuckled hands.
- **At game zoom**: it reads as a squat, hunched beetle-man, darker and heavier than both the scripted figure and kiln 1, with the abdomen and shell dominating; the painting's elegance (long thin segmented limbs, crisp plates) is mostly lost.

### Kiln-method notes
- `tools/blender/kiln_trial.py` (kiln 1, merged) has the same calibration bug in `_ball_factor`: its ellipsoid volumes are about 17 % smaller than meant. Not fixed here (outside this task's touches); it matters only if kiln 1's figure is kept (route choice question 3).
- Kiln wants each review round read by a fresh subagent; none was spawned (this project spawns agents only on the user's request), so the rounds were scored by `fidelity_check.py` and read by the builder.
- The TRELLIS.2 route was not tried (it uploads the sheet to a Hugging Face Space); question 4 of the route choice.
