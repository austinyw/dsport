---
type: task
title: 'Rendered sprites: use the thri-kreen figure for thri-kreen PCs'
description: 'Map the thri-kreen race (pregens and chargen) to the rendered animation 0x7F01 instead of DS1 party figure OJFF 313, behind the same opt-in as the human figure.'
status: draft
task_state: done
verify_none: 'proven by sprite3d_thrikreen_pc (pilot, not in --all: needs the rendered D3TK BAMs; run 2026-12-10 as harness.py --prove tests/scenarios/pilot/sprite3d_thrikreen_pc.json --video hidden on a build with DS_SPRITE3D=build/sprite3d/tk_bam: main''s game FAIL, this build PASS, Kitik 0x7F01 with colours 88/89/4 and races.2da THRI_KREEN 32513; a plain rebuild without the BAMs kept DSPG14 0x6F0D)'
parent: sprite3d-nonhuman-rigs
priority: 7
size: M
depends_on: [/tasks/sprite3d-nonhuman-rigs.md, /tasks/sprite3d-thrikreen-model-rework.md]
touches: [tools/pregens.py, gemrb/sprite3d.json]
tags: [art, sprites, thri-kreen]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Rendered sprites: use the thri-kreen figure for thri-kreen PCs

Follow-up of [sprite3d-nonhuman-rigs](/tasks/sprite3d-nonhuman-rigs.md).

## Goal
A thri-kreen PC (pregen or chargen) uses the rendered thri-kreen animation when the rendered BAMs are in the build, and DS1's party figure otherwise.

## Notes
- Today only `tests/scenarios/pilot/sprite3d_thrikreen.json` reaches 0x7F01 (by `Polymorph(32513)`). Find how the human figure is (or will be) switched on for PCs (sprite3d build-integration tasks) and follow the same route, so both figures switch together.
- Check the in-game size next to DS figures: the model is about 2.0 m to the antenna tips at the shared 60 px/m.
- The chitin is in the skin clown role, so it takes the PC's skin colour (pale on the default Player1): give thri-kreen PCs a sandy yellow-green skin colour (`clowncol.2da` / pregen colours). The shipped pal16 rows that fit (sprite3d-thrikreen-model-rework): skin row 2 (olive-sand), minor row 7 (green) or 4 (brown), metal (the eyes) row 4; `sprite3d_thrikreen.json` sets these after the polymorph. Since [sprite3d-thrikreen-arms-colour](/tasks/sprite3d-thrikreen-arms-colour.md) (2026-12-10, user: "more orange than green"): our own pal16 rows 88 (sandy orange) skin and 89 (rust orange-brown) minor (`tools/pal16.py`), metal row 4.
- Needs the user's look at the shots before it replaces the DS figure.

## Done when
A thri-kreen pregen shows the rendered figure in a scenario shot, with the DS figure kept when the BAMs are absent.

## Result
Result (2026-12-10): done. There was no PC route for the human figure (0x7F00 is reached only by the pilot's Polymorph), so the opt-in is the one every rendered figure has: the BAMs in the build. A `gemrb/sprite3d.json` entry may carry `pc` (DS1 race index, pal16 colour rows); when `build_game.py` adds it, `sprite3d.apply_pc_figures` rewrites `races.2da` / `racetext.2da` ANIM_M/ANIM_F (chargen) and writes `PCFIGCOL.2DA` (applied by the new `DSCharGenRules.SetFigureColours`, every byte of the stat as a CRE load), and `pregens.compile(figures=)` gives Kitik (DSPG14) 0x7F01 with skin 88, minor 89, metal 4. 0x7F01 has `pc: {race: 8, colours: ...}`; the human entry has none yet.
- With the BAMs (re-rendered `--body thrikreen --gear none`: 28 BAMs, 847 frames, tallest 122 px, put in `build/sprite3d/tk_bam` and built with `DS_SPRITE3D`): build log `sprite3d: PC figures 0x6f0d -> 0x7f01 D3TK`; `harness.py --prove tests/scenarios/pilot/sprite3d_thrikreen_pc.json`: main's game FAIL, this build PASS (Kitik's animation 0x7F01 and colours 0x58585858/0x59595959/0x04040404, races.2da THRI_KREEN ANIM_M/F 32513, pcfigcol row, chargen helper on a test PC, mul keeps 0x6F0C, no missing stance BAM).
- Without the BAMs (plain Stage B rebuild): DSPG14 0x6F0D, races.2da THRI_KREEN 28429 28429, PCFIGCOL.2DA only the default `0` row of -1s.
- Shots (`work/review/sprite3d-thrikreen-party-figure/`): tk_pc_party has Kitik beside Torvak, Seline and Navo's DS figures, the same height, thinner, orange. The user's look before main gets the BAMs: [sprite3d-thrikreen-party-figure-review](/tasks/sprite3d-thrikreen-party-figure-review.md).
- Pitfall filed: the build stamp does not track the BAM dir.
