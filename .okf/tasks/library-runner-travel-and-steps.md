---
type: task
title: 'Library runner: default start area, travel SetMap, and remaining non-UI steps'
description: 'Extend logic_runner.cpp / lib_ticks.py to support default start area, SetMap on newly loaded areas after LeaveAreaLUA, and log/journal/move/jump steps so DS2 D2RG44 scenarios (ds2_death_clone_loot, ds2_death_give) and ~10 more logic scenarios can move off the windowed harness.'
status: draft
task_state: done
verify: [ds2_pc_death, ds2_death_give, ds2_death_clone_loot, ds2_shake, cell_door]
parent: library-runner-logic-suite
priority: 3
size: M
depends_on: [/tasks/library-runner-logic-suite.md]
touches: [tools/lib_ticks/logic_runner.cpp, tools/lib_ticks.py, tests/quarantine.json, tests/scenarios/cell_door.json, tests/scenarios/ds2_shake.json, tests/scenarios/ds2_death_clone_loot.json, tests/scenarios/ds2_death_give.json, tests/scenarios/ds2_pc_death.json]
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

## Result (Claude, 2026-12-08)
- `tools/lib_ticks/logic_runner.cpp`, all from what the runner skipped (`Interface::GameLoop`, `GlobalTimer::Update`, GUI scripts); details in [GemRB library mode](/testing/gemrb-library-mode.md) "Travel and the game's start":
  - `AREA ""`: the game's start area (Player1's `AreaName`, from `startare.2da`; DS2 `D2RG32`).
  - Text screens: `EF_TEXTSCREEN` is cleared and the game unpaused after each tick. DS2's `TextScreen("D2INTRO")` had frozen every actor script; Player1 ran no `do`.
  - `GameControl::ChangeMap(Player1)` each tick (the travel), plus the viewport on Player1.
  - Exported `Map::InitActors` patched to `SetMap`+`MarkVisited`, so a travelled-to area has its actors at its first script run.
  - `LibTimerStep`: fades and shakes step each tick, and no scripts run while they are on. A stuck fade had run D2RG44's arrival response one action per tick (~50 ticks).
  - `PARTYDO`; `INFO PlayerN` with dialog and area counters.
- `tools/lib_ticks.py`: `move`/`jump`, `log`/`no_log`, no `start.area`, a `debugmode` group per runner process.
- Moved to `"runner": "lib"`: `cell_door`, `ds2_pc_death`, `ds2_shake`, `ds2_death_give`, `ds2_death_clone_loot`. Each passed 3 of 3 runs, and each failed with its last check inverted. The last two came out of `tests/quarantine.json`.
- `range_mirror` stays windowed: the runner crashes on the zombie's death, and main's runner does too (2 of 3 runs). Filed as [library-runner-death-crash](/tasks/library-runner-death-crash.md). `journal`: no scenario has it as its only blocker.
- The 9 lib scenarios already on the runner still pass. Suites: DS1 `--all` 166/166 (9 lib), DS2 `--all --ds2` 31/31 (5 lib). Gates: DS1 15/15, DS2 14/14.
