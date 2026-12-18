---
type: task
title: 'Models: DS2 static models, batch 5 of 5 (24 sheets)'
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

# Models: DS2 static models, batch 5 of 5 (24 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-03346-pipe-pile](/tasks/turnaround-ds2-03346-pipe-pile.md): `ds2_03346_pipe_pile.jpg`
- [ds2-03347-boards-pile](/tasks/turnaround-ds2-03347-boards-pile.md): `ds2_03347_boards_pile.jpg`
- [ds2-03350-ore-pile](/tasks/turnaround-ds2-03350-ore-pile.md): `ds2_03350_ore_pile.jpg`
- [ds2-03353-mine-cart-ore](/tasks/turnaround-ds2-03353-mine-cart-ore.md): `ds2_03353_mine_cart_ore.jpg`
- [ds2-03380-mine-opening-door](/tasks/turnaround-ds2-03380-mine-opening-door.md): `ds2_03380_mine_opening_door.jpg`
- [ds2-03461-woman-sitting](/tasks/turnaround-ds2-03461-woman-sitting.md): `ds2_03461_woman_sitting.jpg`
- [ds2-03525-kids-toy-tables](/tasks/turnaround-ds2-03525-kids-toy-tables.md): `ds2_03525_kids_toy_tables.jpg`
- [ds2-03527-kids-toy-mats](/tasks/turnaround-ds2-03527-kids-toy-mats.md): `ds2_03527_kids_toy_mats.jpg`
- [ds2-03554-supply-items](/tasks/turnaround-ds2-03554-supply-items.md): `ds2_03554_supply_items.jpg`
- [ds2-03597-old-man-sitting](/tasks/turnaround-ds2-03597-old-man-sitting.md): `ds2_03597_old_man_sitting.jpg`
- [ds2-03612-miner-working](/tasks/turnaround-ds2-03612-miner-working.md): `ds2_03612_miner_working.jpg`
- [ds2-03613-halfgiant-miner-shovel](/tasks/turnaround-ds2-03613-halfgiant-miner-shovel.md): `ds2_03613_halfgiant_miner_shovel.jpg`
- [ds2-03615-mushroom-wood-piles](/tasks/turnaround-ds2-03615-mushroom-wood-piles.md): `ds2_03615_mushroom_wood_piles.jpg`
- [ds2-03733-winch](/tasks/turnaround-ds2-03733-winch.md): `ds2_03733_winch.jpg`
- [ds2-03744-statue-couple](/tasks/turnaround-ds2-03744-statue-couple.md): `ds2_03744_statue_couple.jpg`
- [ds2-03745-statue-roughed-out](/tasks/turnaround-ds2-03745-statue-roughed-out.md): `ds2_03745_statue_roughed_out.jpg`
- [ds2-03746-statue-block](/tasks/turnaround-ds2-03746-statue-block.md): `ds2_03746_statue_block.jpg`
- [ds2-03747-statue-man](/tasks/turnaround-ds2-03747-statue-man.md): `ds2_03747_statue_man.jpg`
- [ds2-03748-statue-lizard](/tasks/turnaround-ds2-03748-statue-lizard.md): `ds2_03748_statue_lizard.jpg`
- [ds2-03749-statue-lizard-rough](/tasks/turnaround-ds2-03749-statue-lizard-rough.md): `ds2_03749_statue_lizard_rough.jpg`
- [ds2-03788-split-grain-bags](/tasks/turnaround-ds2-03788-split-grain-bags.md): `ds2_03788_split_grain_bags.jpg`
- [ds2-03813-tattered-rag-drape](/tasks/turnaround-ds2-03813-tattered-rag-drape.md): `ds2_03813_tattered_rag_drape.jpg`
- [ds2-03833-cots](/tasks/turnaround-ds2-03833-cots.md): `ds2_03833_cots.jpg`
- [ds2-03837-stairs](/tasks/turnaround-ds2-03837-stairs.md): `ds2_03837_stairs.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
