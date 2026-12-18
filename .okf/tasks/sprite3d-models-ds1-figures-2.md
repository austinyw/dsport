---
type: task
title: 'Models: DS1 walking figures (rigged), batch 2 of 5 (13 sheets)'
description: 'Run the settled sheet-to-model pipeline on 13 DS1 turnaround sheets and review each model beside its sprite.'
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

# Models: DS1 walking figures (rigged), batch 2 of 5 (13 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-00724-druid](/tasks/turnaround-ds1-00724-druid.md): `ds1_00724_druid.jpg`
- [ds1-00772-vrock](/tasks/turnaround-ds1-00772-vrock.md): `ds1_00772_vrock.jpg`
- [ds1-00924-human](/tasks/turnaround-ds1-00924-human.md): `ds1_00924_human.jpg`
- [ds1-00980-templar](/tasks/turnaround-ds1-00980-templar.md): `ds1_00980_templar.jpg`
- [ds1-00987-female-halfgiant](/tasks/turnaround-ds1-00987-female-halfgiant.md): `ds1_00987_female_halfgiant.jpg`
- [ds1-01053-female-halfelf](/tasks/turnaround-ds1-01053-female-halfelf.md): `ds1_01053_female_halfelf.jpg`
- [ds1-01077-fire-efreeti](/tasks/turnaround-ds1-01077-fire-efreeti.md): `ds1_01077_fire_efreeti.jpg`
- [ds1-01106-wild-man](/tasks/turnaround-ds1-01106-wild-man.md): `ds1_01106_wild_man.jpg`
- [ds1-01118-zombie](/tasks/turnaround-ds1-01118-zombie.md): `ds1_01118_zombie.jpg`
- [ds1-01131-rock-spirit](/tasks/turnaround-ds1-01131-rock-spirit.md): `ds1_01131_rock_spirit.jpg`
- [ds1-01179-bandit](/tasks/turnaround-ds1-01179-bandit.md): `ds1_01179_bandit.jpg`
- [ds1-01204-wyvern](/tasks/turnaround-ds1-01204-wyvern.md): `ds1_01204_wyvern.jpg`
- [ds1-01342-grey-creature](/tasks/turnaround-ds1-01342-grey-creature.md): `ds1_01342_grey_creature.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
