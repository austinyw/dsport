---
type: task
title: 'Models: DS2 static models, batch 2 of 5 (24 sheets)'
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

# Models: DS2 static models, batch 2 of 5 (24 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-00714-merchant-woman](/tasks/turnaround-ds2-00714-merchant-woman.md): `ds2_00714_merchant_woman.jpg`
- [ds2-00719-female-merchant](/tasks/turnaround-ds2-00719-female-merchant.md): `ds2_00719_female_merchant.jpg`
- [ds2-00720-male-resident](/tasks/turnaround-ds2-00720-male-resident.md): `ds2_00720_male_resident.jpg`
- [ds2-00728-old-well](/tasks/turnaround-ds2-00728-old-well.md): `ds2_00728_old_well.jpg`
- [ds2-00747-old-halfling](/tasks/turnaround-ds2-00747-old-halfling.md): `ds2_00747_old_halfling.jpg`
- [ds2-00785-cooking-pot](/tasks/turnaround-ds2-00785-cooking-pot.md): `ds2_00785_cooking_pot.jpg`
- [ds2-00953-mine-cart](/tasks/turnaround-ds2-00953-mine-cart.md): `ds2_00953_mine_cart.jpg`
- [ds2-01115-torture-rack](/tasks/turnaround-ds2-01115-torture-rack.md): `ds2_01115_torture_rack.jpg`
- [ds2-01160-alchemist-table](/tasks/turnaround-ds2-01160-alchemist-table.md): `ds2_01160_alchemist_table.jpg`
- [ds2-01161-scribe-table](/tasks/turnaround-ds2-01161-scribe-table.md): `ds2_01161_scribe_table.jpg`
- [ds2-01170-scroll-bookcase](/tasks/turnaround-ds2-01170-scroll-bookcase.md): `ds2_01170_scroll_bookcase.jpg`
- [ds2-01185-tapestry](/tasks/turnaround-ds2-01185-tapestry.md): `ds2_01185_tapestry.jpg`
- [ds2-01186-tapestry](/tasks/turnaround-ds2-01186-tapestry.md): `ds2_01186_tapestry.jpg`
- [ds2-01247-pillow-pile](/tasks/turnaround-ds2-01247-pillow-pile.md): `ds2_01247_pillow_pile.jpg`
- [ds2-01249-old-jann-pillow](/tasks/turnaround-ds2-01249-old-jann-pillow.md): `ds2_01249_old_jann_pillow.jpg`
- [ds2-01269-jann-chained-post](/tasks/turnaround-ds2-01269-jann-chained-post.md): `ds2_01269_jann_chained_post.jpg`
- [ds2-01321-food-table](/tasks/turnaround-ds2-01321-food-table.md): `ds2_01321_food_table.jpg`
- [ds2-01323-dead-draxan](/tasks/turnaround-ds2-01323-dead-draxan.md): `ds2_01323_dead_draxan.jpg`
- [ds2-01328-statues](/tasks/turnaround-ds2-01328-statues.md): `ds2_01328_statue.jpg`
- [ds2-01334-stuffed-scroll-bookcase](/tasks/turnaround-ds2-01334-stuffed-scroll-bookcase.md): `ds2_01334_stuffed_scroll_bookcase.jpg`
- [ds2-01335-scroll-pile](/tasks/turnaround-ds2-01335-scroll-pile.md): `ds2_01335_scroll_pile.jpg`
- [ds2-01337-verini-coffin](/tasks/turnaround-ds2-01337-verini-coffin.md): `ds2_01337_verini_coffin.jpg`
- [ds2-01361-dead-verini](/tasks/turnaround-ds2-01361-dead-verini.md): `ds2_01361_dead_verini.jpg`
- [ds2-01582-ornate-tapestry](/tasks/turnaround-ds2-01582-ornate-tapestry.md): `ds2_01582_ornate_tapestry.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
