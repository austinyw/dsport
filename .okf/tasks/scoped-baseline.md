---
type: task
title: 'Sessions build and run the suite only when the task needs it'
description: 'session.py start says from the task''s touches whether a game build is needed, and main''s background rebuilder runs harness.py --all once per game + scenario state, so sessions read that baseline instead of each running it.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/session.py, tools/mainbuild.py, tools/buildstamp.py, .okf/project/task-workflow.md, AGENTS.md]
tags: [workflow, harness, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Scoped build and a shared baseline

**Goal (user request, 2026-12-03):** every session built its worktree (~105 s, 1.5 GB) and ran `harness.py --all` (~3 min) before its first change, even research or notes-only tasks, and every session re-tested the same main commit.

**Result:** done.
- `buildstamp.touched_inputs(touches)`: the touches that need a game build and runs (build inputs, `tests/`, `RUN_TOOLS`). `session.py start` (and a resume) prints `BUILD needed (...)`, `BUILD not needed` or `BUILD unknown (new task)`. On the 2026-12-03 board 10 ready tasks came out `not needed`, all upstream tasks working in `gemrb-wt/`.
- `mainbuild.py serve`: once main's game is up to date, it runs `harness.py --all` when the game (BUILD_STAMP commit) or the scenario side (`HEAD:tests`, `HEAD:tools/harness.py`) differs from `build/baseline.json`'s key, and saves summary, failing and flaky scenarios there (full output `build/baseline.txt`). A merge during the run is built first. `DS_NO_BASELINE=1` turns it off. `session.py start` prints it as `BASELINE ...`, `session.py status` and `mainbuild.py status` as `baseline: ...`.
- task-workflow step 1 and AGENTS.md step 2 now say to build only on `BUILD needed` and to use `BASELINE` instead of a run of your own. The working rule that all scenarios pass before a commit touching the translator or build is unchanged.

Checked: the touches classification over all ready tasks; the baseline parser on a fake `--all` output (failures, a rerun, a flaky line, the failure details after the summary); `baseline_key()` on main's build. The first real baseline runs after this merge (finish queues a rebuild; serve then finds no baseline).
