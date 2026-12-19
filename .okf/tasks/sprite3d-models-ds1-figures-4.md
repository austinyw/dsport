---
type: task
title: 'Models: DS1 walking figures (rigged), batch 4 of 5 (13 sheets)'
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

# Models: DS1 walking figures (rigged), batch 4 of 5 (13 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds1-02053-dwarf-male](/tasks/turnaround-ds1-02053-dwarf-male.md): `ds1_02053_dwarf_male.jpg`
- [ds1-02059-halfelf-woman](/tasks/turnaround-ds1-02059-halfelf-woman.md): `ds1_02059_halfelf_woman.jpg`
- [ds1-02061-halfelf-man](/tasks/turnaround-ds1-02061-halfelf-man.md): `ds1_02061_halfelf_man.jpg`
- [ds1-02068-halfling-man](/tasks/turnaround-ds1-02068-halfling-man.md): `ds1_02068_halfling_man.jpg`
- [ds1-02070-halfling-woman](/tasks/turnaround-ds1-02070-halfling-woman.md): `ds1_02070_halfling_woman.jpg`
- [ds1-02072-halfgiant-male](/tasks/turnaround-ds1-02072-halfgiant-male.md): `ds1_02072_halfgiant_male.jpg`
- [ds1-02074-halfgiant-woman](/tasks/turnaround-ds1-02074-halfgiant-woman.md): `ds1_02074_halfgiant_woman.jpg`
- [ds1-02079-screamer-beetle](/tasks/turnaround-ds1-02079-screamer-beetle.md): `ds1_02079_screamer_beetle.jpg`
- [ds1-02080-screamer-beetle-agitated](/tasks/turnaround-ds1-02080-screamer-beetle-agitated.md): `ds1_02080_screamer_beetle_agitated.jpg`
- [ds1-02093-male-mul](/tasks/turnaround-ds1-02093-male-mul.md): `ds1_02093_male_mul.jpg`
- [ds1-02099-woman](/tasks/turnaround-ds1-02099-woman.md): `ds1_02099_woman.jpg`
- [ds1-02109-air-elemental](/tasks/turnaround-ds1-02109-air-elemental.md): `ds1_02109_air_elemental.jpg`
- [ds1-02118-dune-reaper](/tasks/turnaround-ds1-02118-dune-reaper.md): `ds1_02118_dune_reaper.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
