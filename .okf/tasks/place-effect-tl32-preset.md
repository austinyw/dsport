---
type: task
title: 'place_effect scenario: TL32 already set at start'
description: 'tests/scenarios place_effect fails twice in a serial rerun on the sprite3d-gear-colours build: its first expect Global("TL32","GLOBAL",0) ("in-sight trigger not armed before") finds 1. Check on main and fix the scenario or the script that sets it.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: []
tags: [testing, scenarios]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# place_effect scenario: TL32 already set at start

## Goal
`place_effect` passes in `harness.py --all` and alone.

## Context
- Seen 2026-12-04 in [sprite3d-gear-colours](/tasks/sprite3d-gear-colours.md) (build of 2026-12-04 01:47, branch only touched `tools/items.py` colour effects, so probably unrelated): with 9-12 other GemRB processes running, `--all` had 6 failures; the serial rerun passed everything except `place_effect`, twice, at `expect Global("TL32","GLOBAL",0)`: the global is already 1 at the start.
- After merging main (2026-12-04 14:xx build), `--all -j4` passed 131/131 with `place_effect` failing in parallel and passing on its rerun: so it is a flake, probably a race at area entry rather than a stale global.
- First run it on main's build; if it passes there, find what in the branch sets TL32 early.

## Done when
`place_effect` passes three times in a row on main, or the cause is filed.
