---
type: task
title: 'Models: DS1 static models, batch 1 of 4 (24 sheets)'
description: 'Run the settled sheet-to-model pipeline on 24 DS1 turnaround sheets and review each model beside its sprite.'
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

# Models: DS1 static models, batch 1 of 4 (24 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-00209-orange-table](/tasks/turnaround-ds1-00209-orange-table.md): `ds1_00209_orange_table.jpg`
- [ds1-00215-market-stall](/tasks/turnaround-ds1-00215-market-stall.md): `ds1_00215_market_stall.jpg`
- [ds1-00217-well](/tasks/turnaround-ds1-00217-well.md): `ds1_00217_well.jpg`
- [ds1-00219-market-stall](/tasks/turnaround-ds1-00219-market-stall.md): `ds1_00219_market_stall.jpg`
- [ds1-00224-market-stall](/tasks/turnaround-ds1-00224-market-stall.md): `ds1_00224_market_stall.jpg`
- [ds1-00226-bed](/tasks/turnaround-ds1-00226-bed.md): `ds1_00226_bed.jpg`
- [ds1-00229-broken-statue](/tasks/turnaround-ds1-00229-broken-statue.md): `ds1_00229_broken_statue.jpg`
- [ds1-00230-stone-bed](/tasks/turnaround-ds1-00230-stone-bed.md): `ds1_00230_stone_bed.jpg`
- [ds1-00235-market-stall](/tasks/turnaround-ds1-00235-market-stall.md): `ds1_00235_market_stall.jpg`
- [ds1-00236-market-stall](/tasks/turnaround-ds1-00236-market-stall.md): `ds1_00236_market_stall.jpg`
- [ds1-00241-bone-wall](/tasks/turnaround-ds1-00241-bone-wall.md): `ds1_00241_bone_wall.jpg`
- [ds1-00256-tent](/tasks/turnaround-ds1-00256-tent.md): `ds1_00256_tent.jpg`
- [ds1-00260-bonfire](/tasks/turnaround-ds1-00260-bonfire.md): `ds1_00260_bonfire.jpg`
- [ds1-00261-fire-cauldron](/tasks/turnaround-ds1-00261-fire-cauldron.md): `ds1_00261_fire_cauldron.jpg`
- [ds1-00262-tent](/tasks/turnaround-ds1-00262-tent.md): `ds1_00262_tent.jpg`
- [ds1-00263-stone-arch](/tasks/turnaround-ds1-00263-stone-arch.md): `ds1_00263_stone_arch.jpg`
- [ds1-00272-skeleton](/tasks/turnaround-ds1-00272-skeleton.md): `ds1_00272_skeleton.jpg`
- [ds1-00274-skeleton](/tasks/turnaround-ds1-00274-skeleton.md): `ds1_00274_skeleton.jpg`
- [ds1-00275-skeleton](/tasks/turnaround-ds1-00275-skeleton.md): `ds1_00275_skeleton.jpg`
- [ds1-00278-boulder](/tasks/turnaround-ds1-00278-boulder.md): `ds1_00278_boulder.jpg`
- [ds1-00279-skull-pole](/tasks/turnaround-ds1-00279-skull-pole.md): `ds1_00279_skull_pole.jpg`
- [ds1-00282-pole](/tasks/turnaround-ds1-00282-pole.md): `ds1_00282_pole.jpg`
- [ds1-00283-boulder](/tasks/turnaround-ds1-00283-boulder.md): `ds1_00283_boulder.jpg`
- [ds1-00332-pillar](/tasks/turnaround-ds1-00332-pillar.md): `ds1_00332_pillar.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
