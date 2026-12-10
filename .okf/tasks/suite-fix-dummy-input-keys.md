---
type: task
title: 'ds2_exit_d2rg01 fails on main: exit click never takes the party to D2RG32'
description: 'ds2_exit_d2rg01 fails every DS2 run on main under dummy video: after its click on Exit0 the party never reaches D2RG32 (UNTIL timeout).'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
parent: harness-start-probe-silent-skip
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios]
tags: [harness, scenarios, suite-fix]
verify: [ds2_exit_d2rg01]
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

## Findings (2026-12-10)
- The in-game click was not the cause. The click lands, but on the portrait column. The failing runs' `run.log` ends in `[DSPortraitColumn] press PC 4` with no `WalkTo`. Every run before 3c0779da (ui-portrait-column, 01:56) passed, and nearly every run after it failed. The one exception is 04:57, where the dialog came late and the party had walked anyway.
- The geometry: D2RG01 is 6144 px wide. `GameControl::MoveViewportTo` lets the view go only 64 px past the edge, so the view centre stops at 5568 (the click event's `est`). Area x 6090 is then at screen x 1162 on a 1280 screen, and the column covers 1130-1280. Of Exit0 (x 6048-6141), only area x 6048-6057 is left of the column, at any resolution.
- Fix: the scenario clicks x 6052 (screen x 1124). The hidden area edge is a game issue. Filed as [portrait-column-hides-area-edge](/tasks/portrait-column-hides-area-edge.md) (proposed; the user chooses the fix).

Result: `ds2_exit_d2rg01` clicks Exit0 at x 6052. It passes alone (PASS 4/4, 17 s, dummy video, input in game) and in `harness.py --all --ds2` (37/37 in 228 s, -j4). No engine or driver change.
