---
type: task
title: 'Suite fix: ui_portrait_column double click never opens the inventory'
description: 'ui_portrait_column fails on main at step 9: the harness double press on PC 3''s portrait runs OnPress twice ("press PC 3") but never OnDoublePress, so no WIN_INV opens.'
status: draft
task_state: done
priority: 2
size: S
parent: baseline-regression-2026-12-10-2
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py, gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios/ui_portrait_column.json]
tags: [testing, ui, suite-fix]
verify: [ui_portrait_column]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T11:30:00Z
---

# Suite fix: ui_portrait_column double click never opens the inventory

**Opened (baseline-regression-2026-12-10-2, 2026-12-10):** `ui_portrait_column` (new with ui-portrait-column) fails on main's
baseline of 2026-12-10 05:42 (437189b1) and its rerun, and in the baseline-regression-2026-12-10-2 worktree:
`FAIL step 9: no inventory window after the double click`, then step 11 `'NoneType' object has no attribute 'Close'`.

## Context
- The run log shows `[DSPortraitColumn] press PC 3` but never `double press PC 3`: the `"double": true` press
  (`DSHarness.Press` -> `clicks=2` -> `harness.post_click` posting down/up/down/up with no pause) reaches the
  button as two single presses. Whether SDL counts the second down as a double click from posted messages, or
  GemRB's own double-click detection (EventMgr) needs a time gap or `repeats`, is the open question.
- Not caused by the event proxy added to the column in baseline-regression-2026-12-10-2 (fails the same on main before it).

## Approach
1. `tools/kb.py double click` then check how GemRB 0.9.5 decides a double press (EventMgr / Button) in the ship tree.
2. Fix the harness's double click (a short gap, or the field GemRB reads), not the game, unless the column's binding is wrong.

## Done when
- `tools/harness.py ui_portrait_column` passes.

## Result
- **Result (2026-12-10):** done. Cause: the run is `video dummy` with in-game input, where `DSHarness._InputQueue`
  planned a `click` event as one down/up and ignored its `"clicks": 2`; the driver's `post_click` (window path) already
  posted the second pair. GemRB counts repeats itself (`EventMgr`: same button, within `mouseClickRadius`, within
  `DCDelay`), so `_InputQueue` now adds a second down/up 50 ms after the first up. `harness.py ui_portrait_column`:
  FAIL (steps 9, 11) before, PASS after on dummy video and on `--video hidden`. scenario-format.md's `double` note
  updated.
