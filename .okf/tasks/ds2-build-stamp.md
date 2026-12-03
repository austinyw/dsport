---
type: task
title: 'DS2 build: build stamps and a harness for the DS2 game'
description: 'compile_game(paths.DS2) writes no BUILD_STAMP and harness.py only knows the DS1 game and test cfg. Give the DS2 layout its own stamps and let the harness run a scenario against build/ds2.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/ds2-build-stage-b.md]
touches: [tools/buildstamp.py, tools/harness.py, tools/paths.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: build stamps and a harness for the DS2 game

**Result (agent, 2026-12-03):** done. `paths.Layout.stamp_a`/`stamp_b` (DS2: work/ds2/buildstamp-a.json, build/BUILD_STAMP-ds2.json; DS1 keeps its names); `buildstamp.write_a/write_b/stale` take the layout, `buildstamp.py --ds2`; `build_ds2.extract` and `compile_game(lay)` stamp every layout. `harness.py --ds2` or a scenario's `"game": "ds2"` switches the harness (`use_layout`: src, game, test cfg, log, saves, GUIScripts, its own `build/harness/saves-ds2` store, stale check); `--all` runs one game's scenarios. Checked: `build_ds2.py ab` in a fresh worktree wrote both DS2 stamps, left DS1 sentinel stamps byte-identical, `buildstamp.py --ds2` = fresh; a throwaway `"game": "ds2"` scenario launched GemRB with harness.cfg from darksun-ds2-test.cfg (GamePath build/ds2, gui-ds2, cache-ds2, saves-ds2) and failed in SetupGame.CreateParty: `dspregen` is not in the DS2 build (no DS2 party yet: [ds2-start-new-game](/tasks/ds2-start-new-game.md), noted on [ds2-first-scenario](/tasks/ds2-first-scenario.md)).

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-b](/tasks/ds2-build-stage-b.md). `build_game.compile_game(lay)` stamps only the DS1 game (`buildstamp.STAMP_A` = WORK/ds1/buildstamp-a.json, `STAMP_B` = OUT/BUILD_STAMP.json, for work/ds1/src and build/ds1), so a DS2 Stage B skips the stamp. `harness.py` reads `paths.TEST_CFG` and `paths.LOG` (DS1). [ds2-first-scenario](/tasks/ds2-first-scenario.md) needs the harness on the DS2 game.

## Do
- Per-layout stamp paths (`paths.Layout` gets `stamp_a`/`stamp_b`), written by `build_ds2.extract` and `compile_game(paths.DS2)`; staleness checks take the layout.
- A harness option (or scenario field) that picks `paths.DS2.test_cfg` and `paths.DS2.log`.

## Done when
`build_ds2.py ab` writes DS2 stamps without touching DS1's, and a harness run with the DS2 layout launches `darksun-ds2-test.cfg`.
