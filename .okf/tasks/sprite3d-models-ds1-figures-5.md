---
type: task
title: 'Models: DS1 walking figures (rigged), batch 5 of 5 (13 sheets)'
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

# Models: DS1 walking figures (rigged), batch 5 of 5 (13 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-02123-old-desert-mage](/tasks/turnaround-ds1-02123-old-desert-mage.md): `ds1_02123_old_desert_mage.jpg`
- [ds1-02129-fire-wheel](/tasks/turnaround-ds1-02129-fire-wheel.md): `ds1_02129_fire_wheel.jpg`
- [ds1-02147-daggoran](/tasks/turnaround-ds1-02147-daggoran.md): `ds1_02147_daggoran.jpg`
- [ds1-02151-sand-howler](/tasks/turnaround-ds1-02151-sand-howler.md): `ds1_02151_sand_howler.jpg`
- [ds1-02153-strine](/tasks/turnaround-ds1-02153-strine.md): `ds1_02153_strine.jpg`
- [ds1-02170-water-elemental](/tasks/turnaround-ds1-02170-water-elemental.md): `ds1_02170_water_elemental.jpg`
- [ds1-02186-xorn](/tasks/turnaround-ds1-02186-xorn.md): `ds1_02186_xorn.jpg`
- [ds1-02224-otyugh](/tasks/turnaround-ds1-02224-otyugh.md): `ds1_02224_otyugh.jpg`
- [ds1-02252-genie](/tasks/turnaround-ds1-02252-genie.md): `ds1_02252_genie.jpg`
- [ds1-02319-halfling](/tasks/turnaround-ds1-02319-halfling.md): `ds1_02319_halfling.jpg`
- [ds1-02327-mindhome-person](/tasks/turnaround-ds1-02327-mindhome-person.md): `ds1_02327_mindhome_person.jpg`
- [ds1-02329-mul](/tasks/turnaround-ds1-02329-mul.md): `ds1_02329_mul.jpg`
- [ds1-02426-sout-rampager](/tasks/turnaround-ds1-02426-sout-rampager.md): `ds1_02426_sout_rampager.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
