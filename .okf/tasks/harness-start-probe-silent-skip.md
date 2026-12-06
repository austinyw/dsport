---
type: task
title: 'Harness start check skips silently when its probe times out'
description: 'DSHarness.Setup reads Player1 by a queued SaveObjectLocation; when a dialog or anything else holds it past 3 s, start.pos is not checked and nothing is reported, which hid a bad search_flag start point.'
status: draft
task_state: proposed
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
