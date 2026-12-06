---
type: task
title: 'DS1: the loading screen draws the dragon orb upside down'
description: 'In the DS1 game the load screen (the DS2 clawed hand holding the orb, written by tools/loadui.py) is rendered upside down; find why and fix it, with a shot that proves the orientation.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/loadui.py, gemrb/GUIScripts/darksun/LoadScreen.py, tests/scenarios]
tags: [ds1, ui, bug]
verify: [area_load_screen, ds2_area_load_screen]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T00:00:00Z
---

# DS1: the loading screen draws the dragon orb upside down

**Opened (user, 2026-12-04):** "i also want there to be a task for ds1, currently the loading screen is upside down when it renders the dragon orb".

## What is known
- The load screen is DS2's region-change picture (RESOURCE.GFF BMP 11004, PAL 1002: a clawed hand holding a glowing orb), turned into progress frames by `tools/loadui.py` and shown by `gemrb/GUIScripts/darksun/LoadScreen.py`; DS1 itself shows nothing on a region change ([Area transition screens](/engine/area-transition-screens.md)).
- The right way up: capture 004 in [DS2 screen captures](/reference/ds2-captures.md) (the dragon's head above, the hand holding the orb from below).
- Not checked yet: whether the DS2 game shows it the right way up, whether the whole picture or only the orb fill is flipped, and whether the frames on disk (build output) are already upside down or GemRB flips them when drawing (image format row order, e.g. a bottom-up BMP, or the progress-bar control).

## Do
- Reproduce in the DS1 game with a harness shot of the load screen; look at the frame files the build wrote.
- Fix it in our generated data or GUIScript (never in GemRB), for both games.
- `touches` is a guess until the cause is known.

## Done when
A scenario shot of the DS1 load screen shows the picture the right way up (and the orb filling from the bottom), the DS2 game shows the same, and all scenarios pass.

## Depends on
- Nothing.

## Result (2026-12-06)
- **Cause:** the frames on disk were already upside down (`work/ds1/src/bin/override/DSLD5S.png`: claws above the orb, the dragon's head at the bottom), so the cause was in our data, not GemRB. `loadui.decode` read BMP 11004 with plain `dsimg.decode`, whose RLE reader assumes bottom-up rows; 11004 stores them top-down like the object BMPs (`dsimg.decode_object`). The DS2 game showed the same frames, so it was upside down too.
- **Fix:** `tools/loadui.py` decodes through `dsimg.flipped` and the orb centre is mirrored (`ORB` y 55 -> 144 = 199 - 55). The flipped picture matches DS2 capture 004 (`dsun_004.png`); the bar stays in the dark bottom margin (rows 191-196).
- **Proof:** `area_load_screen` (DS1) now shoots `area_load_40` at 40% progress, and the new `ds2_area_load_screen` (DS2) shoots `ds2_area_load_40`. Both shots are upright and the orb is lit from the bottom up to 40% (the fill edge at shot y ~521 of the orb's 348-636). `.okf/engine/area-transition-screens.md` notes the row order.
- `ds2_area_load_screen` says `covers_existing`: no step can read the picture's orientation, so `--prove` could not make it FAIL on main. The shot is the proof.
- Suites on 6ca20eb5: DS1 `--all` 143/143, DS2 `--all --ds2` 24/24. `ds2_death_give` and `ds2_journal_end` were flaky and passed on rerun (the D2RG44 actor load, pitfalls.md:87; both also failed in main's baseline at the fork point, 2ea54733).
