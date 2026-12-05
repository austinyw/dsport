---
type: task
title: 'Library logic runner: run logic-only scenarios on gemrb_core without a window'
description: 'Turn the tools/lib_ticks PoC into a runner beside harness.py. One process loads the engine once and runs many logic-only scenarios (start area, party, actions, ticks, expects on globals, stats and effects). Then port a few scenarios and compare suite time.'
status: draft
task_state: proposed
parent: gemrb-library-logic-runner
priority: 5
size: L
depends_on: [gemrb-library-logic-runner.md]
touches: [tools/lib_ticks.py, tools/lib_ticks/]
tags: [harness, performance, testing, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Library logic runner

## Goal
Logic-only scenarios run headless through gemrb_core, about 10 times faster each than on the harness, with many of them in one process.

## Context
- PoC and findings: [gemrb-library-logic-runner](/tasks/gemrb-library-logic-runner.md), [GemRB as a library](/testing/gemrb-library-mode.md). A tick takes about 10-28 ms per 1000 ticks, start-up 1.3-2.9 s, and the harness `rest_clock` takes 20 s.
- What the driver must supply: a stub GUI script engine, a GameControl with `DF_FREEZE_SCRIPTS` cleared, and the party. Pregen and custom parties come from Python today (`SetupGame.py`, `DSCharGenRules.FinalizePC`, `dspregen.2da`).
- Dialogs crash (the null WindowManager in `SetCutSceneMode`). So does any start area whose scripts open a dialog. Such scenarios stay on the harness.
- `Interface::guiscript` and `StartGameControl` are reached through member pointers, which ties the driver to the 0.9.5 layout. An engine hook (a library-mode script-engine setter, or null checks) would be an upstream PR task.

## Approach
1. Pick the candidate scenarios: no `click` / `key` / `type` / `hover` / `shot` / dialog step, no `rest` through the GUI, and no rule that runs in Python. List them in this task.
2. Driver: read a JSON (a subset of the scenario format: `start.area`, `pos`, `pre_globals`, party, `do` / `wait` steps, `watch`, `expect` on globals and stats). Reset between scenarios (`QuitGame` + `LoadGame`) so that one process runs a batch, and check that no state leaks from one scenario into the next.
3. Build the party in C++: pregen CREs from `dspregen.2da` plus their spells, matching what `SetupGame.CreateParty` does.
4. Guard dialogs: stop the scenario with an error instead of crashing (for example, check `BeginDialog` targets before ticking, or catch the access violation per scenario).
5. Port 3-5 scenarios (e.g. `rule_tables`, `strength_bonus`, timer logic). Compare pass/fail and time against `harness.py`.

## Done when
A batch of at least 3 ported scenarios passes on the runner with the same expects as the harness. The task records the time for each scenario and for the batch against the harness, and lists which scenarios qualify.
