---
type: task
title: 'Rendered sprites: use the thri-kreen figure for thri-kreen PCs'
description: 'Map the thri-kreen race (pregens and chargen) to the rendered animation 0x7F01 instead of DS1 party figure OJFF 313, behind the same opt-in as the human figure.'
status: draft
task_state: in-progress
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
