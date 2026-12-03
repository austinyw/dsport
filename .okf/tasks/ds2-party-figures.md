---
type: task
title: 'DS2 build: DS2''s own party figures'
description: 'The DS2 build writes the party figures (DPCnn BAMs, avatars rows rules.PC_ANIM_BASE + n) from DS1''s OBJEX OJFF 300-313, because DS2''s OJFF 300-313 are other objects. Find where DS2 keeps its party figures (OBJEX ids by race and sex) and write those.'
status: draft
task_state: in-progress
priority: 6
size: S
depends_on: []
touches: [tools/actors.py, tools/build_ds2.py, tools/sprites.py]
tags: [ds2, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: DS2's own party figures

**Opened (agent, 2026-12-03):** split from [ds2-start-new-game](/tasks/ds2-start-new-game.md).

DS1's party figures are OJFF 300-313 (`sprites.PC_FIGURE_OJFF`), bitmaps 2053-2099. In DS2's OBJEX those ids hold other objects (bitmaps 25, 448, 592...), so `build_ds2.extract` calls `ab.pc_figures(Game(DS1_DATA))` and the DS2 party wears DS1's figures.

## Do
- Find DS2's party figures: the OJFF (or BMP) ids its EXE picks by race and sex (DS1's are in `sprites.py`'s docstring and `rules.pc_figure`).
- Make `pc_figures` take DS2's ids for the DS2 build.

## Done when
The DS2 build's DPCnn BAMs come from DS2's own data, and a DS2 new game shows them.
