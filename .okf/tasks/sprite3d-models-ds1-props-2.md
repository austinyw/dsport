---
type: task
title: 'Models: DS1 static models, batch 2 of 4 (24 sheets)'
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

# Models: DS1 static models, batch 2 of 4 (24 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-00334-broken-pillar](/tasks/turnaround-ds1-00334-broken-pillar.md): `ds1_00334_broken_pillar.jpg`
- [ds1-00353-tree](/tasks/turnaround-ds1-00353-tree.md): `ds1_00353_tree.jpg`
- [ds1-00356-tree](/tasks/turnaround-ds1-00356-tree.md): `ds1_00356_tree.jpg`
- [ds1-00372-magical-experiment](/tasks/turnaround-ds1-00372-magical-experiment.md): `ds1_00372_magical_experiment.jpg`
- [ds1-00373-simple-tent](/tasks/turnaround-ds1-00373-simple-tent.md): `ds1_00373_simple_tent.jpg`
- [ds1-00374-magical-experiment](/tasks/turnaround-ds1-00374-magical-experiment.md): `ds1_00374_magical_experiment.jpg`
- [ds1-00378-magical-experiment](/tasks/turnaround-ds1-00378-magical-experiment.md): `ds1_00378_magical_experiment.jpg`
- [ds1-00396-tent](/tasks/turnaround-ds1-00396-tent.md): `ds1_00396_tent.jpg`
- [ds1-00397-alchemical-workstation](/tasks/turnaround-ds1-00397-alchemical-workstation.md): `ds1_00397_alchemical_workstation.jpg`
- [ds1-00398-alchemical-workstation](/tasks/turnaround-ds1-00398-alchemical-workstation.md): `ds1_00398_alchemical_workstation.jpg`
- [ds1-00461-animal-skull](/tasks/turnaround-ds1-00461-animal-skull.md): `ds1_00461_animal_skull.jpg`
- [ds1-00513-bed](/tasks/turnaround-ds1-00513-bed.md): `ds1_00513_bed.jpg`
- [ds1-00516-cabinet](/tasks/turnaround-ds1-00516-cabinet.md): `ds1_00516_cabinet_closed.jpg`
- [ds1-00517-fur-rug](/tasks/turnaround-ds1-00517-fur-rug.md): `ds1_00517_fur_rug.jpg`
- [ds1-00523-wicked-bed](/tasks/turnaround-ds1-00523-wicked-bed.md): `ds1_00523_wicked_bed.jpg`
- [ds1-00625-market-stall](/tasks/turnaround-ds1-00625-market-stall.md): `ds1_00625_market_stall.jpg`
- [ds1-00626-market-stall](/tasks/turnaround-ds1-00626-market-stall.md): `ds1_00626_market_stall.jpg`
- [ds1-00634-tent](/tasks/turnaround-ds1-00634-tent.md): `ds1_00634_tent.jpg`
- [ds1-00641-bone-bed](/tasks/turnaround-ds1-00641-bone-bed.md): `ds1_00641_bone_bed.jpg`
- [ds1-00648-food-table](/tasks/turnaround-ds1-00648-food-table.md): `ds1_00648_food_table.jpg`
- [ds1-00649-potions-table](/tasks/turnaround-ds1-00649-potions-table.md): `ds1_00649_potions_table.jpg`
- [ds1-00652-arrow-target](/tasks/turnaround-ds1-00652-arrow-target.md): `ds1_00652_arrow_target.jpg`
- [ds1-00657-organizer](/tasks/turnaround-ds1-00657-organizer.md): `ds1_00657_organizer.jpg`
- [ds1-00658-armor-stand](/tasks/turnaround-ds1-00658-armor-stand.md): `ds1_00658_armor_stand.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
