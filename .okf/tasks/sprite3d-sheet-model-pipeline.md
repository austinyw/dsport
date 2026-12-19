---
type: task
title: 'Models: settle the turnaround-sheet to 3D model pipeline on six pilots'
description: 'Turn a finished turnaround sheet into a textured, scaled 3D model (rigged for walking figures) with one command, proven on three props and three figures, timed, and reviewed by the user before the batches run.'
status: draft
task_state: open
priority: 6
size: L
depends_on: [/tasks/sprite3d-game-view-preview.md, /tasks/sprite3d-thrikreen-silhouette.md, /tasks/sprite3d-thrikreen-sheet-projection.md]
touches: []
verify_none: art tooling, models and review renders only; no build input changes until a model is called final
tags: [art, sprites, blender, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
---

# Models: settle the turnaround-sheet to 3D model pipeline on six pilots

**Why (user, 2026-12-18):** 363 sheet tasks are done (`art/turnaround_sheets/`), and the art is being rebuilt in 3D (see `.okf/ideas/art-tools.md`). Only the two thri-kreen pilots have gone from sheet to mesh so far ([sprite3d-image-to-mesh-trellis-run](/tasks/sprite3d-image-to-mesh-trellis-run.md): Pixal3D multi-view in ComfyUI, about 40 s and 13 GB a mesh, texture from the sheet; rigging them is [sprite3d-thrikreen-mesh-rig](/tasks/sprite3d-thrikreen-mesh-rig.md)). The batch tasks `sprite3d-models-*` and [sprite3d-recolour-textures](/tasks/sprite3d-recolour-textures.md) wait on this one.

**Needs ComfyUI running** (the user starts it; a worker cannot, see pitfalls.md), hence `needs-quiet`.

## Settle
- **Views**: cut each sheet into its four views (Front, 3/4, Left Profile, Back). The trellis run found front + left + back works and a mirrored right adds limbs; confirm on props, which are often symmetric.
- **Mesh**: Pixal3D multi-view (the trellis run's `mesh.py` in `work/review/sprite3d-image-to-mesh-trellis-run/`), local only; not blender-kiln for figures (user, 2026-12-18, [sprite3d-kiln-route-choice](/tasks/sprite3d-kiln-route-choice.md)); decimate to a face budget per kind; origin at the feet or base.
- **Scale**: size from the DS sprite (its height in px at the figures' 60 px/m, `art/style.json`), so models stand at game size.
- **Texture (painting)**: the sheet's views projected onto the mesh by the method [sprite3d-thrikreen-sheet-projection](/tasks/sprite3d-thrikreen-sheet-projection.md) builds on the thri-kreen (keep Pixal3D's baked texture only where that projection does worse); check the colours against the sheet (the pilots came out browner).
- **Figures**: rig walking figures to the `render_sprites.py` FIGURES bones (`mesh_to_figure.py`), with what sprite3d-thrikreen-mesh-rig learns about bones at a mesh's own joints. Static models (props, seated or posed people, statues) are not rigged.
- **Outline check**: every rendered figure through `tools/silhouette_check.py` ([sprite3d-thrikreen-silhouette](/tasks/sprite3d-thrikreen-silhouette.md)): head visible and limbs separate in all 8 directions from the game camera; a model that fails is reshaped or listed.
- **Review**: in the game view (`sprite3d.py preview`, [sprite3d-game-view-preview](/tasks/sprite3d-game-view-preview.md)), not raw frames; with the shared lighting and surface settings ([sprite3d-light-shadow](/tasks/sprite3d-light-shadow.md), [sprite3d-seams-noise](/tasks/sprite3d-seams-noise.md)) once they land.
- **Per sheet, in this order (user, 2026-12-19)**: (1) cut the views and set the scale, (2) mesh, (3) rig (walking figures), (4) paint by projection, (5) outline check, (6) game-view review sheet. The runner does all six for one sheet in one command and writes a per-sheet status line the batch tasks tick.
- **Output**: where models and review renders live (`art/models/`? committed or gitignored), and their names (the sheet's stem).
- **Runner**: `tools/sheet_to_model.py` (or similar) that takes a list of sheet tasks, skips models already made, and writes a review render per model next to its DS sprite at the sprite camera.

## Pilots
- [ds2-03118-chess-board](/tasks/turnaround-ds2-03118-chess-board.md): `ds2_03118_chess_board.jpg` (static, simple solid)
- [ds2-03414-potion-shelves](/tasks/turnaround-ds2-03414-potion-shelves.md): `ds2_03414_potion_shelves.jpg` (static, open frame with many small parts)
- [ds2-03149-large-rug](/tasks/turnaround-ds2-03149-large-rug.md): `ds2_03149_large_rug.jpg` (static, flat on the ground)
- [dso-20000-human-male](/tasks/turnaround-dso-20000-human-male.md): `dso_20000_human_male.jpg` (figure, a person (front card only))
- [ds2-02850-creature](/tasks/turnaround-ds2-02850-creature.md): `ds2_02850_creature.jpg` (figure, small biped with a tail (base of 9 recolours))
- [dso-11007-earth-drake](/tasks/turnaround-dso-11007-earth-drake.md): `dso_11007_earth_drake.jpg` (figure, quadruped)

## Done when
The six pilots exist through the runner, each with a review render beside its sprite; time and memory per model are written down; the user has looked at them (needs-user for the review), and each batch task's Approach is updated if the settled steps differ.
