---
type: task
title: 'Harness start check skips silently when its probe times out'
description: 'DSHarness.Setup reads Player1 by a queued SaveObjectLocation; when a dialog or anything else holds it past 3 s, start.pos is not checked and nothing is reported, which hid a bad search_flag start point.'
status: draft
task_state: done
verify_none: no code or scenario change; the fix landed in harness-start-pos-null-probe (feb1315c), this task only re-checked both suites for unchecked start positions
priority: 5
size: S
depends_on: []
parent: search-flag-start-flaky
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios]
tags: [harness, scenarios]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T16:40:00Z
---

# Harness start check skips silently when its probe times out

## Goal
A scenario whose start position was never checked says so, and no suite scenario hides a bad `start.pos`.

## Context
- [search-flag-start-flaky](/tasks/search-flag-start-flaky.md): `Setup` in `gemrb/GUIScripts/darksun/DSHarness.py` queues `SaveObjectLocation("GLOBALDSHPOS",...)` on Player1 and waits 3 s (`probe_until`). If `DSHPOS` is still 0, `at` is None and the `START_POS_SLACK` check is skipped without a note. In search_flag an in-sight greeting opened a dialog in that window, the dialog held the probe, and an unfree start point passed for days.
- Any scenario whose start area arms a greeting that can fire right after the jump may hide the same problem.

## Approach
Emit a NOTE (or fail) when the probe times out with `start.pos` set, run `harness.py --all` and fix each scenario that reports it (move its start point, or hold its greeting from `pre_globals` as [Scenario format](/testing/scenario-format.md) describes).

## Done when
`harness.py --all` passes, and no run reports an unchecked start position.

## Result (2026-12-10)
Already fixed by [harness-start-pos-null-probe](/tasks/harness-start-pos-null-probe.md) (feb1315c, on main): when the probe times out with `start.pos` set, `Setup` keeps it queued (`S["pos_late"]`), `CheckStartPos` checks it once it answers (`start pos=.. at=..`, fail beyond `START_POS_SLACK`), and at the end it emits `WARN start.pos [..] was not checked` if it never answered (`DSHarness.py` `CheckStartPos`/`Setup`). The skip is no longer silent, so this branch changes no code.
Re-check on main's tree (b0cd4d2b) in this worktree: DS1 `harness.py --all` 173/175 and DS2 `--all --ds2` 33/34. No report under `build/harness/runs` contains `was not checked`, so every start position was checked. The 3 failures are unrelated to the start probe and fail every time with input sent inside GemRB under dummy video (`walk_jog_toggle` R key, `ui_portrait_column` double click, `ds2_exit_d2rg01` exit click). They are filed as suite-fix task [suite-fix-dummy-input-keys](/tasks/suite-fix-dummy-input-keys.md).
