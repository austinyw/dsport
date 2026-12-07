---
type: task
title: 'Library logic runner: run logic-only scenarios on gemrb_core without a window'
description: 'Turn the tools/lib_ticks PoC into a runner beside harness.py. One process loads the engine once and runs many logic-only scenarios (start area, party, actions, ticks, expects on globals, stats and effects). Then port a few scenarios and compare suite time.'
status: draft
task_state: done
parent: gemrb-library-logic-runner
priority: 5
size: L
depends_on: [gemrb-library-logic-runner.md]
touches: [tools/lib_ticks.py, tools/lib_ticks/]
verify_none: "Headless gemrb_core library runner (tools/lib_ticks); verified by verifier running lib_ticks.py run --harness on 5 DS1 scenarios + negative test (no game build inputs or scenarios changed)"
tags: [harness, performance, testing, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Library logic runner

## Goal
Logic-only scenarios run headless through gemrb_core, about 10 times faster each than on the harness, with many of them in one process.

Result: `tools/lib_ticks.py run` runs 5 DS1 scenarios with the harness's expects in one process, 12.6 s against 59.9 s on the harness (about 5x; loading the area dominates).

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

## Result (2026-12-06)
- Runner: `tools/lib_ticks.py run [--harness] <scenario ...>` with the driver `tools/lib_ticks/logic_runner.cpp`. How it works and its limits are in [GemRB as a library](/testing/gemrb-library-mode.md), "The logic runner".
- Candidates (approach step 1): the DS1 scenarios without `py`/`click`/`key`/`type`/`hover`/`shot`/`rest`/`dialog`/`talk` steps are `baf_roundtrip`, `cell_door`, `chargen_race_class`, `creature_equipment`, `creature_items`, `init_arm_sets`, the `journal_*` five, `pickup_given`, `range_copy_loop`, `range_creature_pair`, `range_mirror` and `set_area_script`. Of these, `to_commands` converts 7. The rest use `move`, `jump`, `journal`, `combat` or `menu_steps`, or have no start area.
- Ported and passing with the harness's own expects, unchanged: `set_area_script`, `baf_roundtrip`, `init_arm_sets`, `creature_items`, `pickup_given`. They pass in one batch, and `baf_roundtrip` passes again when it runs a second time in the same process. Every new game starts with 1 global (no leak).
- Not passing: `creature_equipment` (a D1RG04 guard runs `StartDialogOverride`, the dialog crash is caught and reported, and the runner restarts with the next scenario) and `range_creature_pair` (the killed Wyvern never becomes dead headless: animations run on wall-clock time; follow-up [gemrb-library-runner-anim-clock](/tasks/gemrb-library-runner-anim-clock.md)).
- Time: the batch took 12.6 s and the same five on the harness took 59.9 s, about 5 times faster. Per-scenario numbers are in the reference page. The goal was about 10 times: loading the game and its area costs 1-4 s per scenario, and ticking is under 0.1 s.
- Engine findings: `Map::InitActors` does nothing in library mode, the tick needs `UpdateFog`, and the dialog crash. Upstream follow-up: [upstream-library-mode-hooks](/tasks/upstream-library-mode-hooks.md).
- Not done: building kit abilities for pregens and custom (list) parties. There is no `move`/`jump`/`journal` step support yet.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: gemrb-library-logic-runner-build: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\gemrb-library-logic-runner-build\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task gemrb-library-logic-runner-build has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `lib_ticks.py run --harness set_area_script baf_roundtrip init_arm_sets creature_items pickup_given baf_roundtrip` and all six runs printed PASS in one process (rc=0, batch 45.5 s on a loaded machine; harness runs 12.9–123.6 s each). A copy of `pickup_given` with two expects deliberately changed failed both (rc=1), so the expects really are checked, and the task and `gemrb-library-mode.md` record per-scenario and batch times and list the qualifying scenarios.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty, so no scenario was added or changed; the runner loads the existing scenario JSONs unchanged.
- check-loosened: n/a - `git diff main...HEAD -- tests/` prints nothing, so no expect, wait or timeout was touched.
- check-todo-delta: n/a - this is a test-runner tool (`tools/lib_ticks*`), not a ds1_/ds2_ translator or script patch task.
- check-followups: pass - the two filed tasks (`gemrb-library-runner-anim-clock` for deaths on the wall-clock animation timer, `upstream-library-mode-hooks` for engine hooks) are new scope beyond the "Done when" of at least 3 ported scenarios passing with recorded times.
