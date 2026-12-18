---
type: task
title: 'Models: DS2 static models, batch 4 of 5 (24 sheets)'
description: 'Run the settled sheet-to-model pipeline on 24 DS2 turnaround sheets and review each model beside its sprite.'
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

# Models: DS2 static models, batch 4 of 5 (24 sheets)

Waits on [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md): use its runner and its settled steps. **Needs ComfyUI running** (`needs-quiet`).

## Sheets
- [ds2-02830-passage-cabinet](/tasks/turnaround-ds2-02830-passage-cabinet.md): `ds2_02830_passage_cabinet_closed.jpg`
- [ds2-02832-cloth-portal-cabinet](/tasks/turnaround-ds2-02832-cloth-portal-cabinet.md): `ds2_02832_cloth_portal_cabinet_closed.jpg`
- [ds2-02834-chaises-lounges](/tasks/turnaround-ds2-02834-chaises-lounges.md): `ds2_02834_chaise.jpg`
- [ds2-02935-green-tent](/tasks/turnaround-ds2-02935-green-tent.md): `ds2_02935_green_tent.jpg`
- [ds2-02939-purple-tent](/tasks/turnaround-ds2-02939-purple-tent.md): `ds2_02939_purple_tent.jpg`
- [ds2-02944-red-tent](/tasks/turnaround-ds2-02944-red-tent.md): `ds2_02944_red_tent.jpg`
- [ds2-02953-teal-white-tent](/tasks/turnaround-ds2-02953-teal-white-tent.md): `ds2_02953_teal_white_tent.jpg`
- [ds2-02964-giant-nest](/tasks/turnaround-ds2-02964-giant-nest.md): `ds2_02964_giant_nest.jpg`
- [ds2-02971-oasis](/tasks/turnaround-ds2-02971-oasis.md): `ds2_02971_oasis.jpg`
- [ds2-02979-knickknack-bookcases](/tasks/turnaround-ds2-02979-knickknack-bookcases.md): `ds2_02979_knickknack_bookcase.jpg`
- [ds2-02999-stone-flame-insert](/tasks/turnaround-ds2-02999-stone-flame-insert.md): `ds2_02999_stone_flame_insert.jpg`
- [ds2-03001-stone-coffin](/tasks/turnaround-ds2-03001-stone-coffin.md): `ds2_03001_stone_coffin.jpg`
- [ds2-03126-target-dummies](/tasks/turnaround-ds2-03126-target-dummies.md): `ds2_03126_target_dummies.jpg`
- [ds2-03129-glass-coffin](/tasks/turnaround-ds2-03129-glass-coffin.md): `ds2_03129_glass_coffin_intact.jpg`
- [ds2-03131-giant-bed-1](/tasks/turnaround-ds2-03131-giant-bed-1.md): `ds2_03131_giant_bed_1.jpg`
- [ds2-03136-giant-bed-2](/tasks/turnaround-ds2-03136-giant-bed-2.md): `ds2_03136_giant_bed_2.jpg`
- [ds2-03140-giant-bed-3](/tasks/turnaround-ds2-03140-giant-bed-3.md): `ds2_03140_giant_bed_3.jpg`
- [ds2-03144-giant-bed-straw](/tasks/turnaround-ds2-03144-giant-bed-straw.md): `ds2_03144_giant_bed_straw.jpg`
- [ds2-03212-marble-pillar](/tasks/turnaround-ds2-03212-marble-pillar.md): `ds2_03212_marble_pillar.jpg`
- [ds2-03214-broken-pillar](/tasks/turnaround-ds2-03214-broken-pillar.md): `ds2_03214_broken_pillar.jpg`
- [ds2-03253-pillory](/tasks/turnaround-ds2-03253-pillory.md): `ds2_03253_pillory.jpg`
- [ds2-03254-pillory-skeleton](/tasks/turnaround-ds2-03254-pillory-skeleton.md): `ds2_03254_pillory_skeleton.jpg`
- [ds2-03344-cut-logs](/tasks/turnaround-ds2-03344-cut-logs.md): `ds2_03344_cut_logs.jpg`
- [ds2-03345-cut-boards](/tasks/turnaround-ds2-03345-cut-boards.md): `ds2_03345_cut_boards.jpg`

## Done when
Each sheet above has its model and a review render beside its DS sprite, checked by eye; a model that fails (wrong shape, torn mesh, wrong scale) is listed in the Result with the reason, and redone or filed as its own task.
