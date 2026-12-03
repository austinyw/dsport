---
type: task
title: 'search_flag flaky under -j3: start point not free'
description: 'In harness --all -j3, search_flag sometimes fails at once with "start.pos [1440, 420] is not a free walkable point: the engine placed Player1 at [1384, 378]", then passes on its rerun.'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [tests/scenarios]
tags: [harness, scenarios, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# search_flag flaky under -j3: start point not free

## Goal
search_flag passes in a parallel `harness.py --all -j3` run without needing a rerun.

## Context
- Seen 2026-12-02 by [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md) (GemRB 0.9.5 plus the cursor backport, which does not touch placement): 106/106 passed, search_flag only on its rerun. Report: `FAIL step -1 start.pos [1440, 420] is not a free walkable point: the engine placed Player1 at [1384, 378]`, after 4 s.
- It is the same scenario and start point every time, so something else is probably on that spot at load in some runs (an actor's spawn position or a moving creature), or the walkability check depends on timing. Compare with [party-member-vanishes-flaky](/tasks/party-member-vanishes-flaky.md).

## Approach
Find what occupies (1440, 420) when it fails (run it repeatedly under load and save the actor positions), then move the start point or make the start check tolerate the engine's nearby placement.
