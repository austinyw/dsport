---
type: task
title: 'Models: DS2 static models, batch 3 of 5 (24 sheets)'
description: 'Run the settled sheet-to-model pipeline on 24 DS2 turnaround sheets and review each model beside its sprite.'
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

# Models: DS2 static models, batch 3 of 5 (24 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-01584-ornate-tapestry](/tasks/turnaround-ds2-01584-ornate-tapestry.md): `ds2_01584_ornate_tapestry.jpg`
- [ds2-01617-draxan-chained](/tasks/turnaround-ds2-01617-draxan-chained.md): `ds2_01617_draxan_chained.jpg`
- [ds2-01618-drapes-open-closed](/tasks/turnaround-ds2-01618-drapes-open-closed.md): `ds2_01618_drapes_open.jpg`
- [ds2-02046-hay-pile](/tasks/turnaround-ds2-02046-hay-pile.md): `ds2_02046_hay_pile.jpg`
- [ds2-02166-large-pillows](/tasks/turnaround-ds2-02166-large-pillows.md): `ds2_02166_large_pillows.jpg`
- [ds2-02348-barrels-crates](/tasks/turnaround-ds2-02348-barrels-crates.md): `ds2_02348_barrels_crates.jpg`
- [ds2-02349-merchant-stall](/tasks/turnaround-ds2-02349-merchant-stall.md): `ds2_02349_merchant_stall.jpg`
- [ds2-02357-merchant-stall](/tasks/turnaround-ds2-02357-merchant-stall.md): `ds2_02357_merchant_stall.jpg`
- [ds2-02359-merchant-stall](/tasks/turnaround-ds2-02359-merchant-stall.md): `ds2_02359_merchant_stall.jpg`
- [ds2-02363-merchant-stall](/tasks/turnaround-ds2-02363-merchant-stall.md): `ds2_02363_merchant_stall.jpg`
- [ds2-02365-tables-jars](/tasks/turnaround-ds2-02365-tables-jars.md): `ds2_02365_tables_jars.jpg`
- [ds2-02446-experimenter-table](/tasks/turnaround-ds2-02446-experimenter-table.md): `ds2_02446_experimenter_table.jpg`
- [ds2-02546-portal-closet](/tasks/turnaround-ds2-02546-portal-closet.md): `ds2_02546_portal_closet_closed.jpg`
- [ds2-02570-templar-sitting](/tasks/turnaround-ds2-02570-templar-sitting.md): `ds2_02570_templar_sitting.jpg`
- [ds2-02571-simple-tent](/tasks/turnaround-ds2-02571-simple-tent.md): `ds2_02571_simple_tent.jpg`
- [ds2-02572-jann-loom](/tasks/turnaround-ds2-02572-jann-loom.md): `ds2_02572_jann_loom.jpg`
- [ds2-02609-potted-tree](/tasks/turnaround-ds2-02609-potted-tree.md): `ds2_02609_potted_tree.jpg`
- [ds2-02614-fountain](/tasks/turnaround-ds2-02614-fountain.md): `ds2_02614_fountain.jpg`
- [ds2-02676-knickknack-bookshelves](/tasks/turnaround-ds2-02676-knickknack-bookshelves.md): `ds2_02676_knickknack_bookshelf.jpg`
- [ds2-02692-pillows](/tasks/turnaround-ds2-02692-pillows.md): `ds2_02692_pillows.jpg`
- [ds2-02705-covered-handcart](/tasks/turnaround-ds2-02705-covered-handcart.md): `ds2_02705_covered_handcart.jpg`
- [ds2-02783-giant-woman-chair](/tasks/turnaround-ds2-02783-giant-woman-chair.md): `ds2_02783_giant_chair.jpg`
- [ds2-02796-weapon-rack](/tasks/turnaround-ds2-02796-weapon-rack.md): `ds2_02796_weapon_rack.jpg`
- [ds2-02805-lava-forge](/tasks/turnaround-ds2-02805-lava-forge.md): `ds2_02805_lava_forge.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
