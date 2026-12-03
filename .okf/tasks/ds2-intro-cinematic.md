---
type: task
title: 'DS2 build: the DS2 intro story, credits and text screens'
description: 'build_ds2.extract runs no cinematics.main (DS1 reads CINE.GFF, which DS2 lacks). DS2 keeps its intro story stills in RESOURCE.GFF BMP 11150-11164 (each with its own PAL), text pages BMP 11101-11138 and credits BMP 11166-11174. Convert them for the DS2 game''s TextScreen/intro.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/ds2-ui-art-rules.md]
touches: [tools/cinematics.py, tools/build_ds2.py, gemrb/GUIScripts/darksun/TextScreen.py, tests/scenarios/ds2_intro.json]
tags: [ds2, cinematics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: the DS2 intro story, credits and text screens

**Opened (agent, 2026-12-03):** split from [ds2-ui-art-rules](/tasks/ds2-ui-art-rules.md).

**Result (agent, 2026-12-03):** `cinematics.ds2` (called by `build_ds2.extract`) writes the 14 intro stills (BMP/PAL 11150-11163, in id order: their drawn-in captions read as one story; CSEQ 1000 is only a MIDI), 11164, the nine credit cards (PAL 1000) and the 38 text pages, plus the sequence 2DAs `D2INTRO` and `D2CREDIT`. `TextScreen.py` plays a 2DA sequence in one window (7 s per still, click/Enter next, Esc ends). The start area runs `TextScreen("D2INTRO")` once before INTR49. Scenario `ds2_intro`. The text pages turned out to be the Lord Warrior's mid-game monologues, not intro captions: [ds2-lord-warrior-pages](/tasks/ds2-lord-warrior-pages.md). The credits wait for the ending: [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md).

## Context
DS2 has no CINE.GFF. Its RESOURCE.GFF (surveyed 2026-12-03 with a contact sheet of every BMP below 20000) holds:
- BMP 11150-11164: 320x200 story stills (the Ravager intro), palettes PAL 11150-11164 (same ids);
- BMP 11101-11138: 122x154 text pages (story captions);
- BMP 11166-11174: credit cards; BMP 11009/11010/11011: title screens with their own PAL (11011 is the start menu's title card, startui.DS2_TITLE);
- some images are stored upside down (11011 is; the credit cards are not): check each.
The five `1.FLI`-`5.FLI` animations in the install root are the ending/transition films ([ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md), [ds2-area-transition-cinematics](/tasks/ds2-area-transition-cinematics.md)); the sequence order may be in `CSEQ 1000` (RESOURCE.GFF, as DS1).

## Do
- Find the order the game shows the stills and captions (CSEQ 1000, the EXE) and write them as cinematics.main does for DS1 (DSCIN*/TextScreen), from `build_ds2.extract`.

## Done when
`build_ds2.py ab` writes the DS2 intro art, and the DS2 game shows it on a new game with no errors in GemRB.log.
