---
type: task
title: 'DS2 build: DS2''s own party figures'
description: 'Done: DS2''s party figures are its own OJFF 300-313 (same order as DS1), animated by the SCMD and CBMP numbered like their BMP; the DS2 build now writes those instead of DS1''s.'
status: draft
task_state: done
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

**Result (agent, 2026-12-03): done.** The premise was wrong: DS2's OJFF 300-313 *are* its party figures, in DS1's race and sex order (human M 25, F 448, dwarf 592/593, elf 691/599, half-elf 780/779, half-giant 598/692, halfling 594/595, mul 596, thri-kreen 3917; half-elves have their own BMPs). They looked like other objects because DS2's frame order differs (11-15 frames) and OJFF +14 is 0: DS2 numbers SCMD and CBMP (the combat sheet) like the BMP ([Dark Sun data formats](/reference/dark-sun-data-formats.md)).
- `actors.pc_figures` reads the build's own game (the `pc_game` parameter is gone) and takes SCMD = BMP when OJFF +14 is 0; `sprites.combat_chunk` reads CBMP when present; `sprites.creature_bam` takes stand and walk from the SCMD's action 0/1 slots.
- DS1 unchanged: all 237 DS1 creature and party BAMs are byte-identical with the old code (script compared HEAD's `sprites.py` with the new one).
- In game: `ds2_new_game` now also checks the party's animation IDs are 0x6F00-0x6F0D and shoots `ds2_party_figures` (Borzak's party in D2RG32 in DS2's figures); `ds2_walk` passes.
- Follow-up: DS2 NPC creatures are all static for the same reason ([ds2-creature-animation](/tasks/ds2-creature-animation.md)).
