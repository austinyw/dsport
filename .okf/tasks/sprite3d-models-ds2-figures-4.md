---
type: task
title: 'Models: DS2 walking figures (rigged), batch 4 of 4 (15 sheets)'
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

# Models: DS2 walking figures (rigged), batch 4 of 4 (15 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-02474-creature](/tasks/turnaround-ds2-02474-creature.md): `ds2_02474_creature.jpg`
- [ds2-02475-creature](/tasks/turnaround-ds2-02475-creature.md): `ds2_02475_creature.jpg`
- [ds2-02537-creature](/tasks/turnaround-ds2-02537-creature.md): `ds2_02537_creature.jpg`
- [ds2-02538-creature](/tasks/turnaround-ds2-02538-creature.md): `ds2_02538_creature.jpg`
- [ds2-02539-creature](/tasks/turnaround-ds2-02539-creature.md): `ds2_02539_creature.jpg`
- [ds2-02540-creature](/tasks/turnaround-ds2-02540-creature.md): `ds2_02540_creature.jpg`
- [ds2-02541-creature](/tasks/turnaround-ds2-02541-creature.md): `ds2_02541_creature.jpg`
- [ds2-02554-creature](/tasks/turnaround-ds2-02554-creature.md): `ds2_02554_creature.jpg`
- [ds2-02555-creature](/tasks/turnaround-ds2-02555-creature.md): `ds2_02555_creature.jpg`
- [ds2-02556-creature](/tasks/turnaround-ds2-02556-creature.md): `ds2_02556_creature.jpg`
- [ds2-02557-creature](/tasks/turnaround-ds2-02557-creature.md): `ds2_02557_creature.jpg`
- [ds2-02575-creature](/tasks/turnaround-ds2-02575-creature.md): `ds2_02575_creature.jpg`
- [ds2-02884-creature](/tasks/turnaround-ds2-02884-creature.md): `ds2_02884_creature.jpg`
- [ds2-02900-creature](/tasks/turnaround-ds2-02900-creature.md): `ds2_02900_creature.jpg`
- [ds2-03605-creature](/tasks/turnaround-ds2-03605-creature.md): `ds2_03605_creature.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
