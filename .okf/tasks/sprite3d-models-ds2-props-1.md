---
type: task
title: 'Models: DS2 static models, batch 1 of 5 (23 sheets)'
description: 'Run the settled sheet-to-model pipeline on 23 DS2 turnaround sheets and review each model beside its sprite.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/sprite3d-sheet-model-pipeline.md]
touches: []
verify_none: art tooling, models and review renders only; no build input changes until a model is called final
tags: [art, sprites, blender, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
---

# Models: DS2 static models, batch 1 of 5 (23 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-00450-cloth-awning](/tasks/turnaround-ds2-00450-cloth-awning.md): `ds2_00450_cloth_awning.jpg`
- [ds2-00455-grain-sacks](/tasks/turnaround-ds2-00455-grain-sacks.md): `ds2_00455_grain_sacks.jpg`
- [ds2-00524-bed](/tasks/turnaround-ds2-00524-bed.md): `ds2_00524_bed.jpg`
- [ds2-00539-green-fur-rug](/tasks/turnaround-ds2-00539-green-fur-rug.md): `ds2_00539_green_fur_rug.jpg`
- [ds2-00540-bed](/tasks/turnaround-ds2-00540-bed.md): `ds2_00540_bed.jpg`
- [ds2-00547-bed-two-pillows](/tasks/turnaround-ds2-00547-bed-two-pillows.md): `ds2_00547_bed_two_pillows.jpg`
- [ds2-00563-furnace](/tasks/turnaround-ds2-00563-furnace.md): `ds2_00563_furnace.jpg`
- [ds2-00564-furnace](/tasks/turnaround-ds2-00564-furnace.md): `ds2_00564_furnace.jpg`
- [ds2-00567-table-benches](/tasks/turnaround-ds2-00567-table-benches.md): `ds2_00567_table_benches.jpg`
- [ds2-00568-table](/tasks/turnaround-ds2-00568-table.md): `ds2_00568_table.jpg`
- [ds2-00577-chair](/tasks/turnaround-ds2-00577-chair.md): `ds2_00577_chair.jpg`
- [ds2-00582-halfling-beds](/tasks/turnaround-ds2-00582-halfling-beds.md): `ds2_00582_halfling_bed.jpg`
- [ds2-00623-broken-obelisk](/tasks/turnaround-ds2-00623-broken-obelisk.md): `ds2_00623_broken_obelisk.jpg`
- [ds2-00624-magic-circle](/tasks/turnaround-ds2-00624-magic-circle.md): `ds2_00624_magic_circle.jpg`
- [ds2-00627-bed](/tasks/turnaround-ds2-00627-bed.md): `ds2_00627_bed.jpg`
- [ds2-00628-herbalist-stations](/tasks/turnaround-ds2-00628-herbalist-stations.md): `ds2_00628_herbalist_station.jpg`
- [ds2-00631-dresser](/tasks/turnaround-ds2-00631-dresser.md): `ds2_00631_dresser_closed.jpg`
- [ds2-00632-cloth-chairs](/tasks/turnaround-ds2-00632-cloth-chairs.md): `ds2_00632_cloth_chair.jpg`
- [ds2-00636-rugs](/tasks/turnaround-ds2-00636-rugs.md): `ds2_00636_rug.jpg`
- [ds2-00648-fire-ring](/tasks/turnaround-ds2-00648-fire-ring.md): `ds2_00648_fire_ring.jpg`
- [ds2-00696-door](/tasks/turnaround-ds2-00696-door.md): `ds2_00696_door.jpg`
- [ds2-00701-tapestry](/tasks/turnaround-ds2-00701-tapestry.md): `ds2_00701_tapestry.jpg`
- [ds2-00703-scroll-bookcase](/tasks/turnaround-ds2-00703-scroll-bookcase.md): `ds2_00703_scroll_bookcase.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
