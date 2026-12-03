---
type: task
title: 'Fix widescreen scenario: DSPAUSE not centred at 1920x1080'
description: 'harness widescreen fails at step 20 on main (2026-12-03): the pause window sits at x=858,y=421 (278x238) instead of the centre of 1920x1080.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun]
tags: [ds1, gui, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Fix widescreen scenario: DSPAUSE not centred at 1920x1080

## Goal
`harness.py widescreen` passes again.

Result (2026-12-03): already fixed on main by cf308a3 (pause-menu-save-name), which changed step 20 to centre the 203 px background image inside the 278 px window (`x*2 + 203 = W`), matching 3743987 (pause-menu-text-centering) that keeps the window at 278 px and moves it only. Re-ran `harness.py widescreen` at 4332d14: pass. No code change.

## Context
- Seen 2026-12-03 in [unsat-global-values](/tasks/unsat-global-values.md) (a dialog-only translator change) and in the pc-stances-load-timeout worktree: both fail the same way, also when run alone, so it comes from main (at becc8b2 or a bit earlier), not from either task.
- Failure: step 20, `AssertionError: ('DSPAUSE not centred', {'x': 858, 'y': 421, 'w': 278, 'h': 238}, 1920, 1080)`. The window's centre is (997, 540): y is centred, x is off by 37 px. Shots: `pause_menu.png` in the run folder.

## Approach
Find which recent commit changed DSPAUSE's size or placement (or the scenario's tolerance), e.g. by running the scenario on older main commits; fix the placement, or the check if the new layout is intended.

## Done when
`harness.py widescreen` passes and `harness.py --all` has no new failures.
