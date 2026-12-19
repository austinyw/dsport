---
type: task
title: 'Models: DS1 walking figures (rigged), batch 1 of 5 (12 sheets)'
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

# Models: DS1 walking figures (rigged), batch 1 of 5 (12 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-00195-human-male](/tasks/turnaround-ds1-00195-human-male.md): `ds1_00195_human_male.jpg`
- [ds1-00223-stone-golem](/tasks/turnaround-ds1-00223-stone-golem.md): `ds1_00223_stone_golem.jpg`
- [ds1-00239-warrior](/tasks/turnaround-ds1-00239-warrior.md): `ds1_00239_warrior.jpg`
- [ds1-00258-dwarf-warrior](/tasks/turnaround-ds1-00258-dwarf-warrior.md): `ds1_00258_dwarf_warrior.jpg`
- [ds1-00280-ssurran](/tasks/turnaround-ds1-00280-ssurran.md): `ds1_00280_ssurran.jpg`
- [ds1-00354-desert-mage](/tasks/turnaround-ds1-00354-desert-mage.md): `ds1_00354_desert_mage.jpg`
- [ds1-00381-giant-scorpion](/tasks/turnaround-ds1-00381-giant-scorpion.md): `ds1_00381_giant_scorpion.jpg`
- [ds1-00384-human-woman](/tasks/turnaround-ds1-00384-human-woman.md): `ds1_00384_human_woman.jpg`
- [ds1-00493-human-hermit](/tasks/turnaround-ds1-00493-human-hermit.md): `ds1_00493_human_hermit.jpg`
- [ds1-00630-desert-mage](/tasks/turnaround-ds1-00630-desert-mage.md): `ds1_00630_desert_mage.jpg`
- [ds1-00676-halfling](/tasks/turnaround-ds1-00676-halfling.md): `ds1_00676_halfling.jpg`
- [ds1-00719-tanarri](/tasks/turnaround-ds1-00719-tanarri.md): `ds1_00719_tanarri.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
