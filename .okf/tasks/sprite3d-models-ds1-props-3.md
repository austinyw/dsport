---
type: task
title: 'Models: DS1 static models, batch 3 of 4 (24 sheets)'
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

# Models: DS1 static models, batch 3 of 4 (24 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-00659-tool-chest](/tasks/turnaround-ds1-00659-tool-chest.md): `ds1_00659_tool_chest.jpg`
- [ds1-00663-empty-armor-stand](/tasks/turnaround-ds1-00663-empty-armor-stand.md): `ds1_00663_empty_armor_stand.jpg`
- [ds1-00664-blacksmith-forge](/tasks/turnaround-ds1-00664-blacksmith-forge.md): `ds1_00664_blacksmith_forge.jpg`
- [ds1-00672-stone-obelisk](/tasks/turnaround-ds1-00672-stone-obelisk.md): `ds1_00672_stone_obelisk.jpg`
- [ds1-00674-barrel](/tasks/turnaround-ds1-00674-barrel.md): `ds1_00674_barrel.jpg`
- [ds1-00686-multi-limbed-golem](/tasks/turnaround-ds1-00686-multi-limbed-golem.md): `ds1_00686_multi_limbed_golem.jpg`
- [ds1-00688-skeleton](/tasks/turnaround-ds1-00688-skeleton.md): `ds1_00688_skeleton.jpg`
- [ds1-00689-dead-body](/tasks/turnaround-ds1-00689-dead-body.md): `ds1_00689_dead_body.jpg`
- [ds1-00690-dead-body](/tasks/turnaround-ds1-00690-dead-body.md): `ds1_00690_dead_body.jpg`
- [ds1-00692-dead-body](/tasks/turnaround-ds1-00692-dead-body.md): `ds1_00692_dead_body.jpg`
- [ds1-00694-mage-bookshelf](/tasks/turnaround-ds1-00694-mage-bookshelf.md): `ds1_00694_mage_bookshelf.jpg`
- [ds1-00695-empty-bookshelf](/tasks/turnaround-ds1-00695-empty-bookshelf.md): `ds1_00695_empty_bookshelf.jpg`
- [ds1-00698-rug](/tasks/turnaround-ds1-00698-rug.md): `ds1_00698_rug.jpg`
- [ds1-00700-tapestries-signs](/tasks/turnaround-ds1-00700-tapestries-signs.md): `ds1_00700_tapestry.jpg`
- [ds1-00706-brazier](/tasks/turnaround-ds1-00706-brazier.md): `ds1_00706_brazier.jpg`
- [ds1-00708-destroyed-bookshelf](/tasks/turnaround-ds1-00708-destroyed-bookshelf.md): `ds1_00708_destroyed_bookshelf.jpg`
- [ds1-00709-bed](/tasks/turnaround-ds1-00709-bed.md): `ds1_00709_bed.jpg`
- [ds1-00710-destroyed-table](/tasks/turnaround-ds1-00710-destroyed-table.md): `ds1_00710_destroyed_table.jpg`
- [ds1-00714-destroyed-rug](/tasks/turnaround-ds1-00714-destroyed-rug.md): `ds1_00714_destroyed_rug.jpg`
- [ds1-00715-destroyed-table](/tasks/turnaround-ds1-00715-destroyed-table.md): `ds1_00715_destroyed_table.jpg`
- [ds1-00778-evil-bed](/tasks/turnaround-ds1-00778-evil-bed.md): `ds1_00778_evil_bed.jpg`
- [ds1-00825-evil-bed](/tasks/turnaround-ds1-00825-evil-bed.md): `ds1_00825_evil_bed.jpg`
- [ds1-00840-evil-bookcase](/tasks/turnaround-ds1-00840-evil-bookcase.md): `ds1_00840_evil_bookcase.jpg`
- [ds1-01112-debris](/tasks/turnaround-ds1-01112-debris.md): `ds1_01112_debris.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
