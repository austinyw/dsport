---
type: task
title: 'DS2 build: start a new DS2 game in the first region'
description: 'A DS2 GameType or Start.py path that starts a new game, with a party, in D2RG01 at the place DS2 starts, from the DS2 build.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/ds2-build-stage-b.md]
touches: [tools/build_ds2.py, gemrb/GUIScripts/darksun]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: start a new DS2 game in the first region

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-a](/tasks/ds2-build-stage-a.md).

## Do
- Find DS2's new-game start region and position in the DS2 EXE, the way DS1's START_REGION/START_PX came from DSUN.EXE (DS:117E/1180). Today `build_ds2.py` uses region 0x01 at its entry, which is a guess.
- Decide how GUIScripts tell the DS2 game from DS1 (the same GameType darksun with a cfg or game.yaml flag, or its own GameType) without changing DS1 behaviour, and which party a new game starts with (DS2 imports a DS1 party or makes one).

## Done when
GemRB with the DS2 test cfg starts a new game in D2RG01 with a party (GemRB.log shows the area loaded).

## Result (agent, 2026-12-03)
- **Start:** DS2 does not start in region 1. DS1's new-game code is `mov [117C],2A; mov [117E],488; mov [1180],152` (`C7 06` stores, DS1 DSUN.EXE file offset 0x1A794). The same three stores sit in DS2's DSUN.EXE at file offset 0x1CD71: `DS:140C/140E/1410` = **region 50 (0x32, RGN032.GFF), (1192, 1496)** original pixels. `build_ds2.START_REGION = 0x32`, `START_PX = (1192, 1496)`, converted with the new shared `rgn2area.to_area` (build_game's nested helper moved there). So the start area is `D2RG32`, not `D2RG01`; the "Done when" names D2RG01 only because of the old guess.
- **GameType:** no GUIScript change was needed. Both games use GameType `darksun`; the start area and position reach GemRB through Stage B's `startpos.2da`, `startare.2da` and `darksun.gam`, which `compile_game` already writes per layout from `game.yaml`.
- **Party:** `compile_game` now writes DS1's pregen parties (`pregens.compile`) for DS2 too (was DS1 only, so `dspregen` was missing and SetupGame died). DS2's OJFF 300-313 are not party figures, so `build_ds2` writes DS1's figures (`ab.pc_figures(Game(DS1_DATA))`). A stand-in: DS2's own party is [ds2-new-game-party](/tasks/ds2-new-game-party.md), its own figures [ds2-party-figures](/tasks/ds2-party-figures.md).
- **Test:** `tests/scenarios/ds2_new_game.json` (`"game": "ds2"`, no start area): the new game is in D2RG32 with four party members.
