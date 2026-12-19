---
type: task
title: 'Models: DSO walking figures (rigged), batch 2 of 2 (10 sheets)'
description: 'Run the settled sheet-to-model pipeline on 10 DSO turnaround sheets and review each model beside its sprite.'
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

# Models: DSO walking figures (rigged), batch 2 of 2 (10 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [dso-20006-halfelf-male](/tasks/turnaround-dso-20006-halfelf-male.md): `dso_20006_halfelf_male.jpg`
- [dso-20007-halfelf-female](/tasks/turnaround-dso-20007-halfelf-female.md): `dso_20007_halfelf_female.jpg`
- [dso-20008-halfgiant-male](/tasks/turnaround-dso-20008-halfgiant-male.md): `dso_20008_halfgiant_male.jpg`
- [dso-20009-halfgiant-female](/tasks/turnaround-dso-20009-halfgiant-female.md): `dso_20009_halfgiant_female.jpg`
- [dso-20010-halfling-male](/tasks/turnaround-dso-20010-halfling-male.md): `dso_20010_halfling_male.jpg`
- [dso-20011-halfling-female](/tasks/turnaround-dso-20011-halfling-female.md): `dso_20011_halfling_female.jpg`
- [dso-20012-mul](/tasks/turnaround-dso-20012-mul.md): `dso_20012_mul.jpg`
- [dso-20013-thrikreen](/tasks/turnaround-dso-20013-thrikreen.md): `dso_20013_thrikreen.jpg`
- [dso-11008-mother-brain](/tasks/turnaround-dso-11008-mother-brain.md): `dso_11008_mother_brain.jpg`
- [dso-13002-box](/tasks/turnaround-dso-13002-box.md): `dso_13002_box_closed.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
