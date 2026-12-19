---
type: task
title: 'Models: DS1 walking figures (rigged), batch 3 of 5 (12 sheets)'
description: 'Run the settled sheet-to-model pipeline on 12 DS1 turnaround sheets and review each model beside its sprite.'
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

# Models: DS1 walking figures (rigged), batch 3 of 5 (12 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-01448-mul-warrior](/tasks/turnaround-ds1-01448-mul-warrior.md): `ds1_01448_mul_warrior.jpg`
- [ds1-01484-soldier](/tasks/turnaround-ds1-01484-soldier.md): `ds1_01484_soldier.jpg`
- [ds1-01563-turban-mage](/tasks/turnaround-ds1-01563-turban-mage.md): `ds1_01563_turban_mage.jpg`
- [ds1-01610-shadow-creature](/tasks/turnaround-ds1-01610-shadow-creature.md): `ds1_01610_shadow_creature.jpg`
- [ds1-01669-human-male](/tasks/turnaround-ds1-01669-human-male.md): `ds1_01669_human_male.jpg`
- [ds1-01679-ratman](/tasks/turnaround-ds1-01679-ratman.md): `ds1_01679_ratman.jpg`
- [ds1-01691-red-slaad](/tasks/turnaround-ds1-01691-red-slaad.md): `ds1_01691_red_slaad.jpg`
- [ds1-01750-old-man](/tasks/turnaround-ds1-01750-old-man.md): `ds1_01750_old_man.jpg`
- [ds1-01781-male-giant](/tasks/turnaround-ds1-01781-male-giant.md): `ds1_01781_male_giant.jpg`
- [ds1-01816-mountain-stalker](/tasks/turnaround-ds1-01816-mountain-stalker.md): `ds1_01816_mountain_stalker.jpg`
- [ds1-01894-bird-critter](/tasks/turnaround-ds1-01894-bird-critter.md): `ds1_01894_bird_critter.jpg`
- [ds1-01907-psurlon](/tasks/turnaround-ds1-01907-psurlon.md): `ds1_01907_psurlon.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
