---
type: task
title: 'Harness: manual mode'
description: 'harness.py <scenario> --manual starts the scenario, then leaves the game to the user: no steps, no quit, no timeout kill; the report is written when the window closes (Alt+F4 too).'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T10:00:00Z
sources:
  - id: idea
    resource: /ideas/harness-record-manual-play.md
    title: 'Record manual play in the harness'
---

# Harness: manual mode

First of three tasks for [Record manual play in the harness](/ideas/harness-record-manual-play.md).

## Goal
Result (2026-12-02): done. `--manual` sets `"manual": true` in the run's scenario; DSHarness skips steps, timeout and Quit, emits a `manual` event; the host waits without limit and reports/archives on exit (PASS = `ready` + no fails). Checked hidden (agents may not run visibly): `read_orders` in manual mode stayed open 205 s (scripted limit 130 s), WM_CLOSE (what Alt+F4 sends) exited it with code 0, report `PASS ... end: manual, closed by the user`; `harness.py --all` passes. The visible run with a real Alt+F4 is left to the user: [harness-manual-mode-user-check](/tasks/harness-manual-mode-user-check.md).

`harness.py <scenario> --manual` applies the scenario's `start` (area, party, globals, items) and then hands the game to the user.

## Context
- Today an empty `steps` list ends the run at once: DSHarness `Finish("steps done")` calls `GemRB.Quit()` (`DSHarness.py`, step loop). The workaround in the Semyon check was a `{"wait": 3500000}` step.
- `--keep-open` exists but only runs the game in the foreground and skips the final kill. DSHarness still quits after the last step, and the host still stops at `timeout + 40` s (`harness.run`).
- The scenario JSON reaches DSHarness through `scenario.json` in the run folder, so a `"manual": true` flag written by the host there is enough for the game side.

- Why the user needs it (2026-12-01, ultrawide check): getting to Jark by hand took three tries through GemRB's console. `Console.Exec` runs `eval`, so only one expression per line works (`import x` and `for` loops are syntax errors); a helper module called as `jark.go()` did not move the party; what worked was `GemRB.ExecuteString('LeaveAreaLUA("D1RG1A","",[2300.1680],0)', 1)`. A manual start at a scenario's `start` (area, pos, globals) removes all of that.

## Approach
1. Host: `--manual` implies the foreground, writes `manual: true` into the run's scenario, and waits with no time limit until the process exits.
2. DSHarness: in manual mode skip the steps and never call Finish/Quit. Emit `ready` as now.
3. On exit, the host builds the usual report from `events.jsonl`, using whatever events exist (no `done` event is expected), and archives it like a scripted run.

## Done when
`harness.py read_orders --manual` opens the game at the scenario start, stays open until the user closes the window (Alt+F4 tested), and then prints a report and archives it. Scripted runs are unchanged (`harness.py --all` passes).

## Depends on
- Nothing: this task can start now.
