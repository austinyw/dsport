---
type: task
title: 'Models: DSO walking figures (rigged), batch 1 of 2 (9 sheets)'
description: 'Run the settled sheet-to-model pipeline on 9 DSO turnaround sheets and review each model beside its sprite.'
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

# Models: DSO walking figures (rigged), batch 1 of 2 (9 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [dso-11001-tarrasque](/tasks/turnaround-dso-11001-tarrasque.md): `dso_11001_tarrasque.jpg`
- [dso-11005-air-drake](/tasks/turnaround-dso-11005-air-drake.md): `dso_11005_air_drake.jpg`
- [dso-11006-fire-drake](/tasks/turnaround-dso-11006-fire-drake.md): `dso_11006_fire_drake.jpg`
- [dso-13009-clay-person](/tasks/turnaround-dso-13009-clay-person.md): `dso_13009_clay_person.jpg`
- [dso-20001-human-female](/tasks/turnaround-dso-20001-human-female.md): `dso_20001_human_female.jpg`
- [dso-20002-dwarf-male](/tasks/turnaround-dso-20002-dwarf-male.md): `dso_20002_dwarf_male.jpg`
- [dso-20003-dwarf-female](/tasks/turnaround-dso-20003-dwarf-female.md): `dso_20003_dwarf_female.jpg`
- [dso-20004-elf-male](/tasks/turnaround-dso-20004-elf-male.md): `dso_20004_elf_male.jpg`
- [dso-20005-elf-female](/tasks/turnaround-dso-20005-elf-female.md): `dso_20005_elf_female.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
