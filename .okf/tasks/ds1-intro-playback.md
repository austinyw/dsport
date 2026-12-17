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

**Dismissal proof (2026-12-17, after verifier fail 1):** `TextScreen.PlayMovie` logs how long the movie ran, and the scenarios require under 60 s of the intro's 100.5 s and under 25 s of the decree's 45.1 s. With the keys: pass, 11/11 and 7/7. Copies without one key each fail on that check alone: `ds1_intro` without the DSINTRO key 10/11 (ran 100 s), without the DSDECREE key 10/11 (45 s), `ds1_decree` without its key 6/7 (45 s).

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: The scenarios do not prove dismissal: with the DSINTRO or DSDECREE key removed, `ds1_intro` still passes 11/11 (118 s and 84 s instead of 44 s), and `ds1_decree` without its key passes 7/7 with `--video hidden` (55 s instead of 15 s), because the "movie ... ended" log line is also printed when the film runs out. Make both scenarios fail when the key does nothing, for example by having `TextScreen.PlayMovie` log or store the elapsed time and asserting it is well below the film length (intro under about 60 s of 100.5 s, decree under about 25 s of 45.1 s), or by setting timeouts that a full-length movie exceeds; then confirm that copies without each key fail on that check, correct the labels, and rerun `--prove ds1_intro` and the gate. The game itself needs no change, as keys do end both movies.

- check-done-when: fail - Export, ACF 9 seal, order, single decree and the DSSHOWINTRO run are confirmed by my build and 157 s full run, but the required scenario proof of dismissal is missing, since `ds1_intro` passes 11/11 with either movie's key removed.
- check-scenarios: fail - They use the real path (menu presses, posted keys, the area script), but "a key ended the intro", "a key ended the decree" and "the key ended the movie (45 s long) within this scenario's time" only match the "movie ... ended" log line, which also appears when no key is sent.
- check-loosened: fail - `ds1_decree` replaced its check that Enter closes the decree page with a log line that passes without the key (7/7 in 55 s with `--video hidden`), and nothing else covers dismissal; the other replaced checks follow from the page becoming a movie.
- check-todo-delta: n/a - The diff touches no translator code or script patches, only the movie renderer, its build call, GUIScripts and the harness.
- check-followups: pass - The only new task, `ds1-ending-cinematic`, covers ACF 11-13 (ending and credits), which lie outside this task's menu and new-game boundaries.
