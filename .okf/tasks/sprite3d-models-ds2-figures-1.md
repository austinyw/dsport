---
type: task
title: 'Models: DS2 walking figures (rigged), batch 1 of 4 (15 sheets)'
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

# Models: DS2 walking figures (rigged), batch 1 of 4 (15 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-00025-creature](/tasks/turnaround-ds2-00025-creature.md): `ds2_00025_creature.jpg`
- [ds2-00448-creature](/tasks/turnaround-ds2-00448-creature.md): `ds2_00448_creature.jpg`
- [ds2-00592-creature](/tasks/turnaround-ds2-00592-creature.md): `ds2_00592_creature.jpg`
- [ds2-00593-creature](/tasks/turnaround-ds2-00593-creature.md): `ds2_00593_creature.jpg`
- [ds2-00594-creature](/tasks/turnaround-ds2-00594-creature.md): `ds2_00594_creature.jpg`
- [ds2-00595-creature](/tasks/turnaround-ds2-00595-creature.md): `ds2_00595_creature.jpg`
- [ds2-00596-creature](/tasks/turnaround-ds2-00596-creature.md): `ds2_00596_creature.jpg`
- [ds2-00598-creature](/tasks/turnaround-ds2-00598-creature.md): `ds2_00598_creature.jpg`
- [ds2-00599-creature](/tasks/turnaround-ds2-00599-creature.md): `ds2_00599_creature.jpg`
- [ds2-00692-creature](/tasks/turnaround-ds2-00692-creature.md): `ds2_00692_creature.jpg`
- [ds2-00693-creature](/tasks/turnaround-ds2-00693-creature.md): `ds2_00693_creature.jpg`
- [ds2-00716-beggar](/tasks/turnaround-ds2-00716-beggar.md): `ds2_00716_beggar.jpg`
- [ds2-00718-male-merchant](/tasks/turnaround-ds2-00718-male-merchant.md): `ds2_00718_male_merchant.jpg`
- [ds2-00779-creature](/tasks/turnaround-ds2-00779-creature.md): `ds2_00779_creature.jpg`
- [ds2-00780-creature](/tasks/turnaround-ds2-00780-creature.md): `ds2_00780_creature.jpg`

## Done when
Every sheet above has, through the pipeline's runner ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md), changed 2026-12-19 per user): (1) views cut and scale set, (2) mesh, (3) rig (walking figures), (4) painted by projecting the sheet, (5) outline check passed (`tools/silhouette_check.py`: head visible, limbs separate in all 8 directions), (6) a game-view review sheet (`sprite3d.py preview`) beside its DS sprite. The Result lists one line per sheet with the six ticks; a model that fails a step (wrong shape, torn mesh, wrong scale, failed outline) is listed with the reason, and redone or filed as its own task.
