---
type: task
title: 'DS1: play the CINE.GFF sequences in the observed GOG order'
description: 'Use the GOG timing check and decoded ACF bank directory to build and play the DS1 intro.'
status: draft
task_state: done
parent: ds1-intro-cinematic
depends_on: [/tasks/ds1-intro-cinematic.md]
priority: 6
size: L
touches: [tools/cinematics.py, tools/build_game.py, gemrb/GUIScripts/darksun/Start.py, gemrb/GUIScripts/darksun/TextScreen.py, tests/scenarios]
tags: [ds1, cinematics]
verify: [ds1_intro, ds1_decree, start_menu, cinematic_screen]
---

## Done when

Use [the ACF notes](/reference/ds1-captures.md) and the parent playback check to export banked frames with palette changes, measured holds and still overlays. Source the decree seal from ACF 9. Play via TextScreen or MVE at the observed menu and new-game boundaries, avoiding a duplicate decree. Respect SkipIntroVideos and prove playback, order and dismissal with a DSSHOWINTRO harness scenario alongside ds1_decree.

## Findings

- The recording is sharp enough to time every clip: opcode meanings, the 104 ms tick and the fades are in [ds1-captures](/reference/ds1-captures.md), "Opcodes and pacing".
- `tools/acf2mve.py` (Stage A) renders ACF 1-8 as `DSINTRO.mve` (100.5 s) and ACF 9-10 as `DSDECREE.mve` (45.1 s), with GSEQ 26 and 27 as their sound (`mvesnd.2da`). It shares the MVE writer with `fli2mve.py`.
- `Start.py` plays the intro before the first menu, once per program run. The start area's `TextScreen("DSDECREE")` now plays the movie; the still page, its tables and the seal colours copied from capture 005 are gone (ACF 9 sets all 256 colours).
- That ACF 10 follows the decree is inferred from the music (102 fades track 27 at its end), not seen: the recording's player pressed a key during the decree.
- After the decree the game runs four ticks and the arena's opening dialog (S002E051) pauses it, with or without the movie; the scenarios check that dialog.

**Result (2026-12-17):** DS1 shows its intro before the first menu and the decree movie after START GAME, both with their music, both ended by any key and skipped by SkipIntroVideos. Proof: `ds1_intro` (order SSI, AD&D, title, menu, decree by shot colours; dismissal; no replay) and `ds1_decree` pass; an undisturbed run of both movies took 157 s in all (100.5 s + 45.1 s of film) and reached the menu and the arena. Against the GOG recording the clips lie 0.1 s early to 0.7 s late. The sound was not compared by ear. Follow-up: [ds1-ending-cinematic](/tasks/ds1-ending-cinematic.md).
