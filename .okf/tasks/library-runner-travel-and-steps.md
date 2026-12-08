---
type: task
title: 'Library runner: default start area, travel SetMap, and remaining non-UI steps'
description: 'Extend logic_runner.cpp / lib_ticks.py to support default start area, SetMap on newly loaded areas after LeaveAreaLUA, and log/journal/move/jump steps so DS2 D2RG44 scenarios (ds2_death_clone_loot, ds2_death_give) and ~10 more logic scenarios can move off the windowed harness.'
status: draft
task_state: open
parent: library-runner-logic-suite
priority: 3
size: M
depends_on: [/tasks/library-runner-logic-suite.md]
touches: [tools/lib_ticks/logic_runner.cpp, tools/lib_ticks.py, tests/scenarios, tests/scenarios/ds2_death_clone_loot.json, tests/scenarios/ds2_death_give.json, tests/scenarios/ds2_pc_death.json]
tags: [harness, testing, performance, gemrb]
generated:
  by: antigravity/gemini
  at: 2026-12-07T09:53:00Z
---

# Library runner: default start area, travel SetMap, and remaining non-UI steps

## Context
The survey in [gemrb-library-mode](/testing/gemrb-library-mode.md) found 7 DS2 and 21 DS1 non-UI scenarios that only miss a few runner capabilities:
- **Default start area + area-travel `SetMap`**: `ds2_death_clone_loot`, `ds2_death_give` (both currently quarantined D2RG44 load-timeout flakers), and `ds2_pc_death` omit `start.area` (starting in `D2RG32`) and travel via `LeaveAreaLUA`. `Map::InitActors` returns early under `UseAsLibrary=1`, so `logic_runner.cpp` needs to call `SetMap` whenever the current area changes.
- **Simple steps**: `log` (`ds2_shake`), `move` (`cell_door`), `jump` (`range_mirror`), `journal` (`journal_entries`, `journal_escape`, `journal_gem_given`, `journal_alliance`, `journal_teaquetzl`, `ds2_journal`).

## Done when
- Default start area and area-travel `SetMap` work in `logic_runner.cpp`; `ds2_death_clone_loot`, `ds2_death_give`, and `ds2_pc_death` (plus any simple-step scenarios ported) pass on `"runner": "lib"` and fail when an expect is broken.
