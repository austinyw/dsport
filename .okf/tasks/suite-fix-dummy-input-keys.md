---
type: task
title: 'ds2_exit_d2rg01 fails on main: exit click never takes the party to D2RG32'
description: 'ds2_exit_d2rg01 fails every DS2 run on main under dummy video: after its click on Exit0 the party never reaches D2RG32 (UNTIL timeout).'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
parent: harness-start-probe-silent-skip
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios]
tags: [harness, scenarios, suite-fix]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T06:00:00Z
---

# ds2_exit_d2rg01 fails on main

## Goal
Make `ds2_exit_d2rg01` pass again in `harness.py --all --ds2`.

## Context
- Found by harness-start-probe-silent-skip (2026-12-10) on main's tree b0cd4d2b: DS2 `--all --ds2` 33/34, `ds2_exit_d2rg01` failed twice (with rerun): `UNTIL timeout: AreaCheckObject("D2RG32",Player1)` after its `{"click": [6090, 4224]}` on Exit0, all DS2 runs dummy video. Main's own runs at 07:09, 07:26 and 07:29 on 2026-12-10 (`build/harness/runs/*-ds2_exit_d2rg01/report.txt`) fail the same way (`expects 1/4`).
- [ds2-exit-walk-in](/tasks/ds2-exit-walk-in.md) says a real click on that exit works, so the in-game click may not be landing.
- Suspect: aec58401 "harness: send clicks, keys and text from inside GemRB on dummy-video runs" (2026-12-10).
- The other two failures first filed here are covered elsewhere: `walk_jog_toggle` was fixed by baseline-regression-2026-12-10-2, and `ui_portrait_column` is [ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md).

## Approach
Compare the run with the window (if the harness can force it) against the in-game click path. Fix the in-game click delivery, or mark the step as needing the window.

## Done when
`ds2_exit_d2rg01` passes in `harness.py --all --ds2` and in a single run (or is shown to fail for another reason and gets its own task).
