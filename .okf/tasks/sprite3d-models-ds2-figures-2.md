---
type: task
title: 'Models: DS2 walking figures (rigged), batch 2 of 4 (15 sheets)'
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

# Models: DS2 walking figures (rigged), batch 2 of 4 (15 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-00849-creature](/tasks/turnaround-ds2-00849-creature.md): `ds2_00849_creature.jpg`
- [ds2-00914-creature](/tasks/turnaround-ds2-00914-creature.md): `ds2_00914_creature.jpg`
- [ds2-00915-creature](/tasks/turnaround-ds2-00915-creature.md): `ds2_00915_creature.jpg`
- [ds2-01412-creature](/tasks/turnaround-ds2-01412-creature.md): `ds2_01412_creature.jpg`
- [ds2-01475-phantom](/tasks/turnaround-ds2-01475-phantom.md): `ds2_01475_phantom.jpg`
- [ds2-01753-creature](/tasks/turnaround-ds2-01753-creature.md): `ds2_01753_creature.jpg`
- [ds2-01754-creature](/tasks/turnaround-ds2-01754-creature.md): `ds2_01754_creature.jpg`
- [ds2-01755-creature](/tasks/turnaround-ds2-01755-creature.md): `ds2_01755_creature.jpg`
- [ds2-01756-creature](/tasks/turnaround-ds2-01756-creature.md): `ds2_01756_creature.jpg`
- [ds2-01881-creature](/tasks/turnaround-ds2-01881-creature.md): `ds2_01881_creature.jpg`
- [ds2-02345-creature](/tasks/turnaround-ds2-02345-creature.md): `ds2_02345_creature.jpg`
- [ds2-02394-creature](/tasks/turnaround-ds2-02394-creature.md): `ds2_02394_creature.jpg`
- [ds2-02395-creature](/tasks/turnaround-ds2-02395-creature.md): `ds2_02395_creature.jpg`
- [ds2-02403-creature](/tasks/turnaround-ds2-02403-creature.md): `ds2_02403_creature.jpg`
- [ds2-02405-creature](/tasks/turnaround-ds2-02405-creature.md): `ds2_02405_creature.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
