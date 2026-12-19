---
type: task
title: 'Keep the full Stage A when an iteration partial runs after a gate'
description: 'An iteration partial Stage A in a worktree replaces the full work/<game>/src a gate built, so the next gate round rebuilds full (30-60 min). Keep the full output, e.g. a separate src for partials, or restore it.'
status: draft
task_state: proposed
parent: partial-stage-a-usage-measure
priority: 3
size: S
depends_on: []
touches: []
tags: [build, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T06:45:00Z
---

**Found by** [partial-stage-a-usage-measure](/tasks/partial-stage-a-usage-measure.md) (2026-12-19).

## Why
In 9.4 h of workers, range-mirror-native-nto (DS2 full at the 22:00 gate, partial at 00:19) and ds2-partial-scripts-phase (full 21:30 gate, partial 21:37, full again 23:06 gate, 56 min) paid a second full Stage A only because the partial overwrote the full one. Every sent-back task that iterates with a partial pays this.

## Do
- Make an iteration partial leave the gate's full Stage A usable: build the partial into its own src (or keep the full one aside and restore it), and let the gate reuse the full one when its inputs are unchanged.
- Show with `tools/build_times.py --tree <slug>` on a sent-back task that the second gate round skips the full Stage A.
