---
type: task
title: 'Models: DS1 static models, batch 4 of 4 (24 sheets)'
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

# Models: DS1 static models, batch 4 of 4 (24 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-01117-evil-bed](/tasks/turnaround-ds1-01117-evil-bed.md): `ds1_01117_evil_bed.jpg`
- [ds1-01124-desert-robed-woman](/tasks/turnaround-ds1-01124-desert-robed-woman.md): `ds1_01124_desert_robed_woman.jpg`
- [ds1-01208-weapon-storage](/tasks/turnaround-ds1-01208-weapon-storage.md): `ds1_01208_weapon_storage.jpg`
- [ds1-01210-willow-tree](/tasks/turnaround-ds1-01210-willow-tree.md): `ds1_01210_willow_tree.jpg`
- [ds1-01352-pillowed-hammock](/tasks/turnaround-ds1-01352-pillowed-hammock.md): `ds1_01352_pillowed_hammock.jpg`
- [ds1-01353-loom](/tasks/turnaround-ds1-01353-loom.md): `ds1_01353_loom.jpg`
- [ds1-01366-skeleton](/tasks/turnaround-ds1-01366-skeleton.md): `ds1_01366_skeleton.jpg`
- [ds1-01370-fabric-stack](/tasks/turnaround-ds1-01370-fabric-stack.md): `ds1_01370_fabric_stack.jpg`
- [ds1-01374-drape-closed](/tasks/turnaround-ds1-01374-drape-closed.md): `ds1_01374_drape_closed.jpg`
- [ds1-01374-drape-open](/tasks/turnaround-ds1-01374-drape-open.md): `ds1_01374_drape_open.jpg`
- [ds1-01444-crystal-chunk](/tasks/turnaround-ds1-01444-crystal-chunk.md): `ds1_01444_crystal_chunk.jpg`
- [ds1-01446-big-crystal-chunk](/tasks/turnaround-ds1-01446-big-crystal-chunk.md): `ds1_01446_big_crystal_chunk.jpg`
- [ds1-01461-dust-whirlwind](/tasks/turnaround-ds1-01461-dust-whirlwind.md): `ds1_01461_dust_whirlwind.jpg`
- [ds1-01617-skull-pile](/tasks/turnaround-ds1-01617-skull-pile.md): `ds1_01617_skull_pile.jpg`
- [ds1-01761-extravagant-hearth](/tasks/turnaround-ds1-01761-extravagant-hearth.md): `ds1_01761_extravagant_hearth.jpg`
- [ds1-01763-water-trough](/tasks/turnaround-ds1-01763-water-trough.md): `ds1_01763_water_trough.jpg`
- [ds1-01766-sewer-grate](/tasks/turnaround-ds1-01766-sewer-grate.md): `ds1_01766_sewer_grate_closed.jpg`
- [ds1-01845-debris](/tasks/turnaround-ds1-01845-debris.md): `ds1_01845_debris.jpg`
- [ds1-01896-tied-prisoner](/tasks/turnaround-ds1-01896-tied-prisoner.md): `ds1_01896_tied_prisoner.jpg`
- [ds1-01899-dead-body](/tasks/turnaround-ds1-01899-dead-body.md): `ds1_01899_dead_body.jpg`
- [ds1-02239-snake-statue-broken](/tasks/turnaround-ds1-02239-snake-statue-broken.md): `ds1_02239_snake_statue_broken.jpg`
- [ds1-02240-snake-statue-base](/tasks/turnaround-ds1-02240-snake-statue-base.md): `ds1_02240_snake_statue_base.jpg`
- [ds1-02246-snake-statue-complete](/tasks/turnaround-ds1-02246-snake-statue-complete.md): `ds1_02246_snake_statue_complete.jpg`
- [ds1-02289-torture-rack](/tasks/turnaround-ds1-02289-torture-rack.md): `ds1_02289_torture_rack.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
