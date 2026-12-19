---
type: task
title: 'Models: DS2 walking figures (rigged), batch 3 of 4 (15 sheets)'
description: 'Run the settled sheet-to-model pipeline on 15 DS2 turnaround sheets and review each model beside its sprite.'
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

# Models: DS2 walking figures (rigged), batch 3 of 4 (15 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-02410-creature](/tasks/turnaround-ds2-02410-creature.md): `ds2_02410_creature.jpg`
- [ds2-02415-creature](/tasks/turnaround-ds2-02415-creature.md): `ds2_02415_creature.jpg`
- [ds2-02417-creature](/tasks/turnaround-ds2-02417-creature.md): `ds2_02417_creature.jpg`
- [ds2-02420-creature](/tasks/turnaround-ds2-02420-creature.md): `ds2_02420_creature.jpg`
- [ds2-02425-creature](/tasks/turnaround-ds2-02425-creature.md): `ds2_02425_creature.jpg`
- [ds2-02432-creature](/tasks/turnaround-ds2-02432-creature.md): `ds2_02432_creature.jpg`
- [ds2-02453-creature](/tasks/turnaround-ds2-02453-creature.md): `ds2_02453_creature.jpg`
- [ds2-02458-creature](/tasks/turnaround-ds2-02458-creature.md): `ds2_02458_creature.jpg`
- [ds2-02461-creature](/tasks/turnaround-ds2-02461-creature.md): `ds2_02461_creature.jpg`
- [ds2-02467-creature](/tasks/turnaround-ds2-02467-creature.md): `ds2_02467_creature.jpg`
- [ds2-02468-creature](/tasks/turnaround-ds2-02468-creature.md): `ds2_02468_creature.jpg`
- [ds2-02469-creature](/tasks/turnaround-ds2-02469-creature.md): `ds2_02469_creature.jpg`
- [ds2-02470-creature](/tasks/turnaround-ds2-02470-creature.md): `ds2_02470_creature.jpg`
- [ds2-02472-creature](/tasks/turnaround-ds2-02472-creature.md): `ds2_02472_creature.jpg`
- [ds2-02473-creature](/tasks/turnaround-ds2-02473-creature.md): `ds2_02473_creature.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
