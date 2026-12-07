---
type: task
title: 'Library runner: run the logic scenarios headless as part of the suite'
description: 'Port the scenarios with no UI or click steps to the tick-clock library runner and let harness.py --all and --gate run them there, so machine load cannot make them time out. Prioritised over further harness flake fixes (user, 2026-12-06).'
status: draft
task_state: open
priority: 2
size: L
depends_on: [/tasks/gemrb-library-runner-combat-port.md]
touches: [tools/lib_ticks/, tools/lib_ticks.py, tools/harness.py, .okf/testing/gemrb-library-mode.md, .okf/testing/scenario-format.md]
tags: [harness, testing, performance, gemrb]
reads: [.okf/testing/gemrb-library-mode.md, .okf/tasks/suite-gate-slimdown-plan.md]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-07T02:50:00Z
---

# Library runner: run the logic scenarios headless as part of the suite

## Goal
Scenarios that test game logic (scripts, dialog state, combat, effects, timers) run on game ticks with no window and no wall clock, so they give the same result on a busy machine. Only scenarios that need the real UI (clicks, windows, key presses, rendering) stay on the windowed harness.

## Context
- The flakes are load timeouts of wall-clock waits: [suite-gate-slimdown-plan](/tasks/suite-gate-slimdown-plan.md).
- [GemRB as a library](/testing/gemrb-library-mode.md): about 2-3 s per logic scenario on the runner against 10-20 s on the harness, most of it start-up. `lib_ticks.to_commands` maps scenario steps to runner commands and prints SKIP for the ones it cannot do.
- Musts that still hold: players run a released GemRB, so the runner is a test tool only; a scenario must still drive the changed path the way the game does (the verifier's "scenarios" check).

## Approach (a suggestion)
1. Survey: run `lib_ticks.to_commands` over every scenario in `tests/scenarios/` for both games and table them: runs as is / needs step X / needs the UI. Put the table in `gemrb-library-mode.md`. Split this task by missing step if the list is long (file the parts, keep this one for the suite wiring).
2. Port the "runs as is" set and check each gives the harness's result on the same build (pass and, with a deliberately broken expect, fail).
3. A scenario field, e.g. `"runner": "lib"`, set only on scenarios proven in step 2. `harness.py --all` / `--gate` run those through the runner and the rest as today; `--windowed` forces the old path for comparison.
4. Report in the result line: how many scenarios moved, suite wall time before and after, and which `work/flaky.log` scenarios are now on the runner.

## Done when
- The survey table is in `gemrb-library-mode.md`.
- Every scenario marked `"runner": "lib"` passes on the runner and fails there when its expect is broken.
- `harness.py --all` runs the marked scenarios headless and writes one receipt for both kinds.
