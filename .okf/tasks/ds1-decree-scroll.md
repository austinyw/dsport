---
type: task
title: 'DS1: King Tectuktitlay''s decree page after START GAME'
description: 'Show the decree page of DS1 capture 005 (CINE.GFF BMA 9 frame 0, a baked image) once after START GAME, before the arena, as a TextScreen.'
status: draft
task_state: done
parent: note-window-paper-frame
priority: 7
size: M
touches: [tools/cinematics.py, tools/build_game.py, gemrb/GUIScripts/darksun/TextScreen.py, tests/scenarios/ds1_decree.json]
tags: [ui, art, ds1, cinematics]
verify: [ds1_decree, cinematic_screen]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

**Opened (agent, 2026-12-12):** follow-up of [note-window-paper-frame](/tasks/note-window-paper-frame.md). **Rescoped (agent, 2026-12-13):** the first premise (GPL dialog text on the knob scroll BMP 17000) was wrong, see Findings.

## Goal
Show King Tectuktitlay's decree (DS1 capture 005: parchment, "By order of the Mighty and Omnipotent King Tectuktitlay ... Let the games begin!", red seal) once after START GAME, before the arena, as the original does (captures 004 menu -> 005 decree -> 006 arena).

## Findings
- The decree is no GPL text: none of the 217 GPL + 33 MAS chunks (`tools/gpl.py` dump) hold it, nor DSUN.EXE, RESOURCE.GFF or CINE.GFF as text. GPL 2 at 0x0761 is one of five arena announcer variants (SHOW_PIC 119 portrait + PRINT_STRING "Citizens of Draj!"), plain dialog with no scroll mode.
- It is CINE.GFF BMA 9 frame 0 (320x200 RLE; frame 1 is only the torn edges): its palette indices equal capture 005's pixel for pixel (64000/64000). BMP 17000 (knob scroll) is not in the capture.
- Colours: CINE PAL 10 matches every used index up to 160; 161-192 (the seal) are zero in PAL 10 and in no PAL/CPAL of any DS1 GFF (searched as 6-bit triples), so they come from capture 005's live VGA palette, stored as 6-bit values (`cinematics.DECREE_SEAL`). The result is within 3 per channel of the capture (x4 vs x255/63 scaling).

## Do
- `cinematics.ds1_decree` writes DSDECRB (3x) / DSDECRS (2x) and the one-row DSDECREE sequence 2DA (hold 15 s); `build_game.new_game_decree` prepends a once-only `TextScreen("DSDECREE")` block (global DS1DECREE) to the start area's script.
- TextScreen.py skips every 2DA sequence (not only multi-row ones) under SkipIntroVideos unless DSSHOWINTRO is set, so suite scenarios never stop at the page.
- Scenario `ds1_decree`.
- Follow-up: the rest of DS1's intro, [ds1-intro-cinematic](/tasks/ds1-intro-cinematic.md).

**Result (agent, 2026-12-13):** done. A new DS1 game opens on the decree page (3x, 960x600 at 1280x720; the harness shot matches capture 005), Enter/click/Esc or 15 s closes it and the start area's script goes on. `ds1_decree` and `cinematic_screen` pass.

## Justification
The user likes the paper/scroll frames for text (2026-12-04); this is DS1's one decree-style text, and the original shows it on every new game.
